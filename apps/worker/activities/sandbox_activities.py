import logging
from typing import Any

from temporalio import activity
from temporalio.exceptions import ApplicationError

logger = logging.getLogger(__name__)


class SandboxActivities:
    """Activities for running scripts in the Python sandbox."""

    @activity.defn(name="run_python_sandbox")
    async def run_python_sandbox(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        Physical bridge to the PythonDockerNode.
        """
        from apps.core.lib.python_sandbox import PythonSandboxNode

        script = params.get("script", "")
        # Identity law (VOY-ARCH-LAW-00 §7): activity params carry the STATED
        # tenant of the workflow source (the API that started it). A missing
        # tenant is REFUSED with a named reason (Temporal ApplicationError,
        # message intact) — a tenant is never invented; a stated one proceeds
        # verbatim into the sandbox execution.
        tenant_id = params.get("tenant_id") or ""
        if not str(tenant_id).strip():
            raise ApplicationError(
                "identity required: state the caller's tenant claim; tenant_id is never invented",
                non_retryable=True,
            )
        dependencies = params.get("dependencies", [])

        # Execute genuine docker wrapper natively
        result = await PythonSandboxNode.execute_script(
            script_content=script,
            parameters={"deps": dependencies},
            tenant_id=tenant_id,
        )

        return result
