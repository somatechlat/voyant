"""Module-level helper functions for the ontology function execution sandbox.

Moved verbatim from apps/ontology/function_runner.py (kept outside the
class for testability). Every name is re-exported unchanged from
``apps.ontology.function_runner``.
"""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
from typing import Any

logger = logging.getLogger("apps.ontology.function_runner")

# ---------------------------------------------------------------------------
# Module-level helpers (kept outside the class for testability)
# ---------------------------------------------------------------------------


def _build_python_wrapper(
    source_code: str, entry_point: str, input_data: dict[str, Any]
) -> str:
    """Build a Python wrapper script that calls the user function and
    prints the JSON result to stdout.

    ONT-F-029: The wrapper handles serialization so the subprocess
    always produces machine-readable output.
    """
    input_json = json.dumps(input_data)
    return (
        "import json, sys\n"
        "try:\n"
        f"    __input__ = {input_json}\n"
        "    __code__ = " + repr(source_code) + "\n"
        "    exec(__code__, __ns__ := {})\n"
        f"    if '{entry_point}' not in __ns__:\n"
        f"        print(json.dumps({{'__error__': 'Entry point \\'{entry_point}\\' not found'}}), file=sys.stderr)\n"
        "        sys.exit(1)\n"
        f"    __result__ = __ns__['{entry_point}'](__input__)\n"
        "    print(json.dumps(__result__))\n"
        "except Exception as e:\n"
        "    import traceback\n"
        "    traceback.print_exc()\n"
        "    sys.exit(1)\n"
    )


def _build_typescript_wrapper(
    source_code: str,
    entry_point: str,
    input_data: dict[str, Any],
) -> str:
    """Build a TypeScript wrapper that calls the user function and prints
    JSON output to stdout.

    ONT-F-029: Mirrors the Python wrapper pattern for TypeScript.
    """
    input_json = json.dumps(input_data)
    return (
        "// Auto-generated wrapper\n"
        "const input = " + input_json + ";\n"
        "\n"
        "// --- User code ---\n" + source_code + "\n"
        "// --- Entry point dispatch ---\n"
        "try {\n"
        f"  const fn = (globalThis as any)['{entry_point}'] ?? eval('{entry_point}');\n"
        "  if (typeof fn !== 'function') {\n"
        f"    console.error('Entry point \\'{entry_point}\\' is not a function');\n"
        "    process.exit(1);\n"
        "  }\n"
        "  const result = fn(input);\n"
        "  if (result && typeof result.then === 'function') {\n"
        "    result.then((r: any) => {\n"
        "      console.log(JSON.stringify(r));\n"
        "    }).catch((e: any) => {\n"
        "      console.error(e);\n"
        "      process.exit(1);\n"
        "    });\n"
        "  } else {\n"
        "    console.log(JSON.stringify(result));\n"
        "  }\n"
        "} catch (e) {\n"
        "  console.error(e);\n"
        "  process.exit(1);\n"
        "}\n"
    )


def _detect_ts_runtime() -> str | None:
    """Detect an available TypeScript runtime on the system.

    ONT-F-033: Prefers ``bun`` (fast) then falls back to ``npx tsx``.
    Returns the command string or None.
    """
    if shutil.which("bun"):
        return "bun"
    if shutil.which("npx"):
        # Verify tsx is available via npx
        try:
            subprocess.run(
                ["npx", "tsx", "--version"],
                capture_output=True,
                timeout=10,
            )
            return "npx tsx"
        except (subprocess.TimeoutExpired, FileNotFoundError) as exc:
            # npx/tsx is not usable here — fall through to the next runner
            # candidate. This is startup capability detection across
            # candidate runners, not engine switching on a runtime outage.
            logger.debug("npx tsx probe failed: %s", exc)
    if shutil.which("ts-node"):
        return "ts-node"
    return None


_UNPARSED = object()


def _try_parse_json(text: str) -> Any:
    """Try to parse text as JSON, returning ``_UNPARSED`` when it is not valid.

    Candidate scanning over untrusted function output: a non-JSON candidate
    is classified here (not swallowed as an error) — the caller raises when no
    candidate parses.
    """
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return _UNPARSED


def _parse_output(stdout: str, stderr: str) -> Any:
    """Parse JSON output from subprocess stdout.

    Attempts to find the last valid JSON value in stdout (functions may
    print debug lines before the result).

    Raises:
        _ExecutionError: If no valid JSON is found.
    """
    # Try the full stdout first (most common — single JSON line)
    stdout = stdout.strip()
    if not stdout:
        raise _ExecutionError("Function produced no output", logs=stderr)

    parsed = _try_parse_json(stdout)
    if parsed is not _UNPARSED:
        return parsed

    # Fallback: try last line (debug prints + JSON on last line)
    for line in reversed(stdout.splitlines()):
        line = line.strip()
        if not line:
            continue
        parsed = _try_parse_json(line)
        if parsed is not _UNPARSED:
            return parsed

    raise _ExecutionError(
        f"Function output is not valid JSON: {stdout[:500]}",
        logs=stderr,
    )


class _ExecutionError(Exception):
    """Internal error raised during function execution.

    Carries optional subprocess logs for inclusion in FunctionResult.
    """

    def __init__(self, message: str, logs: str = "") -> None:
        super().__init__(message)
        self.logs = logs
