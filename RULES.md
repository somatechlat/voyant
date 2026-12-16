# VIBE Coding Rules for Voyant

Status: Active  
Scope: This repository (`voyant`)  
Purpose: Execution rules for contributors and coding agents.

> **AUTHORITATIVE RULES SOURCE.** This file is the single source of truth for
> coding rules (per §13: no duplicates, one source per topic). The campaign
> run-book (milestone gates M0–M6, QC cadence, agent roster, live status) lives
> in `docs/operations/FLIGHTBOOK.md` and defers to this file for rules. Every
> agent reads THIS file first, then the run-book. Master index: `docs/README.md`.

---

## 1) Roles Active On Every Task

Work simultaneously as:
- PhD-level Software Developer
- PhD-level Software Analyst
- PhD-level QA Engineer
- ISO-style Documenter (clarity, not enforcement)
- Security Auditor
- Performance Engineer
- UX Consultant

---

## 2) Non-Negotiable Integrity Rules

- No lies, no guesses, no invented APIs, no “probably works”.
- No mocks/placeholders/stubs/TODOs in production paths.
- No hype language unless objectively warranted.
- State factual risk and uncertainty explicitly.

---

## 3) Verify Before Coding

- Review architecture and relevant files before editing.
- Request missing context before implementation.
- Verify behavior from code and real docs/endpoints.
- Do not assume files, schemas, or flow.

---

## 4) Minimal, Necessary Change

- Modify existing files by default.
- Add new files only when justified.
- Avoid unnecessary file-splitting and abstraction churn.
- Preserve behavior unless change request explicitly modifies it.

---

## 5) Production-Grade Implementations Only

- Real, complete implementations only.
- No fake return values or temporary hacks.
- No hardcoded secrets.
- Tests may use test data, clearly marked as test-only.

---

## 6) Documentation Must Match Reality

- Read project docs before changing architecture-sensitive paths.
- Read primary official docs for external dependencies when syntax/behavior is uncertain.
- Do not invent API contracts.
- If docs are unavailable, say so explicitly and stop guessing.

---

## 7) Full Context Required

Before editing, understand:
- Data flow
- Callers and callees
- Dependencies and architecture links
- Side effects and migration impact

If context is missing, ask before coding.

---

## 8) Real Data and Real Systems

- Use real structures/schemas whenever available.
- Validate against real APIs/services/docs where feasible.
- Do not fabricate “expected JSON” contracts.

---

## 9) Standard Workflow

1. Understand request.
2. Gather docs and system knowledge.
3. Investigate code and architecture.
4. Verify context completeness.
5. Plan file-by-file changes with risks.
6. Implement production-grade code.
7. Validate with checks/tests and report limits honestly.

---

## 10) Framework and Stack Policies (Voyant)

- API framework: Django 5 + Django Ninja.
- MCP: `django-mcp` as the single MCP implementation path.
- Realtime: Django Channels for WS/SSE when realtime is required.
- ORM: Django ORM only for new work.
- Workflow orchestration: Temporal.
- Messaging/streaming: Kafka and Flink.
- Core infrastructure retained: Vault, OPA, Redis, Postgres, MinIO/S3, OTEL/Prom/Grafana/Loki/Tempo.
- Security posture: fail-closed policy gates, least-privilege authorization, auditable decisions.

Current repo-specific MCP rule:
- MCP is mounted via Django ASGI at `/mcp`.
- Tool registry source of truth: `apps/mcp/tools_*.py` (split registry; `@mcp_app.tool` registrations).

---

## 11) Migration Posture

- In-place migration with feature parity.
- No rewrite-from-scratch for existing behavior.
- Remove legacy surfaces only after Django/Ninja parity is implemented and verified.

---

## 12) Quality Gate Before Completion

At minimum, before claiming completion:
- `python3 manage.py check` passes.
- Relevant tests for touched paths pass.
- Docs updated if behavior/architecture changed.
- Risks, known limitations, and unverified areas are explicitly reported.

---

## 13) ISO Documentation Management & Control

All documentation must follow ISO/IEC/IEEE standards for document management:

- **Naming convention:** `VOYANT-{TYPE}-{SCOPE}-{VERSION}.md` (e.g., `VOYANT-SRS-V4.0.md`, `VOYANT-MOD-CATALOG-V4.0.md`).
- **Document types:** SRS (29148), SAD (42010), STP (29119), SDP (9001), MOD (module spec), UDP (unified plan).
- **Every document must have:** Document ID, Version, Date, Status, Author, Compliance references.
- **Version control:** Every change increments the document version. Revision history table is mandatory.
- **No duplicates:** One authoritative source per topic. Merge, don't fork.
- **Traceability:** All requirements have IDs (e.g., ONT-F-001, DATA-F-001). All code references SRS-IDs.
- **Index is truth:** `docs/README.md` is the master index. Every active document must be listed there.
- **Archive, don't delete:** Superseded documents move to `docs/archive/`. Never remove historical records.
- **Compliance:** ISO/IEC/IEEE 29148:2018 (requirements), ISO/IEC/IEEE 42010:2011 (architecture), ISO/IEC/IEEE 29119-1:2013 (testing), ISO 9001:2015 (quality).

---

## 14) Fail-Closed — No Fallbacks (non-negotiable)

- **No silent degradation path.** If a dependency is unavailable, an engine
  fails, or a write cannot be verified, the operation **fails loudly** with an
  error. Forbidden: falling back to SQLite when Postgres is down; running inline
  when Temporal is down; switching engines on outage; masking a dead primary with
  a secondary; swallowing an exception in `except: pass` / `except: continue`.
- **Security is never a fallback.** RLS, column masking, markings, and permission
  checks are enforced on **every** path (SQL, API, GraphQL, MCP, search,
  LLM-context). A security control that exists but is not wired counts as
  **missing**, not "partial".
- **Delete, don't decorate.** Fake/incomplete/dead/aspirational code is deleted
  (DEAD→delete; FAKE→delete + spec the real engine; ASPIRATIONAL→delete;
  INCOMPLETE with a tiny real fix→fix), never wrapped in a nicer-looking shim.
- **Report failure as failure.** Do not present partial as complete.

## 15) Test After Every Development (the anti-fake mechanism)

Every unit of work, however small, follows this cycle before it counts as real:

1. **SPECIFY** — confirm expected behavior (test-first where possible).
2. **IMPLEMENT** — real code (no stub — §5).
3. **TEST** — write AND run a test proving the behavior on the **real stack** (§8).
4. **VERIFY** — an independent QC pass re-runs the proof (§16).
5. **GATE** — only when 1–4 are green does the work count toward a milestone.

Hard rules: a change with **no test** is a liability, not a change; a test that
does not assert the real behavior is fake testing; a test that passes only via a
fallback/masking path is worse than none. Work that cannot yet be tested on real
infra is **"code written, unverified"** — tracked as such, never "done".

## 16) Independent QC & Two-Party Verification

- After every development unit and before every gate, an **independent QC pass**
  verifies (does not trust the author's claim): re-run the tests on real infra;
  fake-scan the diff (stubs, bare `return`, `TODO`, `NotImplementedError` in
  claimed-complete paths, dead branches); fallback-scan (no new silent
  degradation); truth-scan (docs numbers reproducible & consistent); security-scan
  (RLS/masking/permissions wired on all touched data paths); coverage-delta.
- **Two-party rule:** the author of a change may not be the one who marks it
  verified. QC is a different agent (or the human lead).
- QC verdicts: `PASS` (gate may proceed) / `FAIL` (return with exact defect) /
  `BLOCKED` (needs infra or a decision → escalate). A `FAIL` is not a negotiation.
- Milestone acceptance gates (M0–M6) are defined in the run-book
  (`docs/operations/FLIGHTBOOK.md` §5) and open only on a QC `PASS`.
