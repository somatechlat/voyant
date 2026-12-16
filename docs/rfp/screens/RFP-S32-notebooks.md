# RFP-S32 — Notebooks

**Chapter ID:** VOYANT-RFP-S32-2026-12-16 · **Bound spec (normative annex):**
`docs/design/screens/32-notebooks.md` · **Bound mockup:**
`docs/design/mockups/32-notebooks.html` · **Pillar:** RFP-SCOPE §1 Pillar 8 — Verticals B
(Notebooks 32: agent cells with sandboxes + receipts, human version-publish REJECT-SELF, buffer
restatement law, Git folder/sync truth, 11 one binding) · **Package/milestone:** PKG-V6 Collab +
Notebooks vertical · M6 (RFP-00 §5).
**Status:** `draft · pending user approval gate` (RFP-00 §7) · **Compliance:** ISO/IEC/IEEE 29148:2018
· **Laws:** VOY-EXC-LAW-01/02 · VOY-UIUX-D-01 dual-drive · VOY-UIUX-D-02 LLM-agnostic · fail-closed ·
receipts or it did not happen · honesty markers permanent. IDs agree with the annex (RFP-00 §0).

---

## §1 Scope binding

**Owns (per adjudication `docs/design/research/2026-12-16-overlap-adjudication.md` O-39 cells/
versions + buffer restatement VOY-32-011).** This screen is the **sole owner of notebook cells,
cell outputs and notebook versions** — one cell store, one version history, one publish gate
(VOY-32-013). The adjudication's buffer-restatement law is binding here: **no agent message or
receipt may claim a result the sandbox run did not return** (VOY-32-011) — every agent-proposed
change is restated into the visible buffer before execution and **the agent cannot run unseen
code** (VOY-32-013). Agent cells execute **only sandboxed + receipted** (VOY-32-011).
**Version publish is human-only** — `Publicar versión · solo humano`, the rule rendered **inside
the affordance**, never prose-only (VOY-32-005) — and per-change acceptance is human-only
(REJECT-SELF): each agent-proposed change renders its own `Aceptar` / `Rechazar` pair and the
agent's own accept attempt is refused with a denial receipt (VOY-32-015). Screen 11's widget
traceability **cites and deep-links** this screen's cells/versions — 11 keeps no duplicated version
store (VOY-32-013).

**Deep links instead of duplicates.** 11 = `Convertir a dashboard` keeps 11's live query binding
(VOY-32-007) and widget traceability deep-links here (VOY-32-013) · 19 = `Programar job` hand-off +
production job registration authority (VOY-32-009) · 20 = compute targets for the picker
(VOY-32-008) · 21 = the export menu, export owner (VOY-32-016, O-31) · 09 = AEGIS policy classes +
cell sovereignty + N-02 · 14 = `/v1/approvals` for agent-drafted share requests (VOY-32-010) ·
15 = receipts ledger · 24 = shared tool-call/policy-trace row (O-06).

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S32-001 | The notebooks list shall render per notebook: owner, language mix (Python · SQL · Scala · R counts), last editor + age, Git status (`●sync` / `●1 commit sin push`) and compute attached — with honest badges `SIN PUSH` / `SIN COMPUTE` when absent | VOY-32-001 | AC-32-001 | 32 · region D · Notebooks rows + status badges | research §2.1 "Notebooks + repos + jobs-as-code" row (`partial`) + register §4.2 Git-folders/repo-organized notebooks adoption (Databricks) |
| RFP-S32-002 | The editor shall render a cell list of code and markdown cells with per-cell language pill, execution counter and run controls (`Ejecutar celda`, `Ejecutar todo`, `Reiniciar kernel`) labeled with honest execution scope (SQL → `live` engine; Python/Scala/R → sandbox `spec-only · gap`) | VOY-32-002 | AC-32-002 | 32 · region E · cells + run controls + scope pills | 08-PALANTIR-BENCHMARK §8 must-clone #14 code-run-debug loop (CLONE+AGENTIC) · research §2.1 notebook row |
| RFP-S32-003 | Outputs shall render as tables, charts or errors with snapshot citations (`ventas-2026@snap-8f3a`) and receipt ids; an error output shall render `resultado desconocido ≠ 0` — never a fabricated success | VOY-32-003 | AC-32-003 | 32 · region E · outputs + snapshot citation chips | register §1.1 honest-status-semantics row (CR3 · CR5) · N-02 invariant (09 §8 — cited, never restated) |
| RFP-S32-004 | Coauthoring presence (editor + active cell) and inline comment threads (04 pattern, including `agent-drafted comment — awaiting human review`) shall be shown per cell | VOY-32-004 | AC-32-004 | 32 · region H · presence avatars + cell threads | research §2 "AI-generated comments with human review" (04, CLONE+AGENTIC) · V4 Databricks coauthoring finding (side-by-side + per-field citations + coauthoring) |
| RFP-S32-005 | Automatic version history (auto snapshots + published versions) with `Ver diff`, and a Git panel (`Pull` / `Push`, branch status) shall be rendered; `Publicar versión` shall be human-only with the rule rendered **inside the affordance** (`Publicar versión · solo humano`) | VOY-32-005 | AC-32-005 | 32 · region G · Versions + `Ver diff` + `Publicar versión · solo humano` | 08 §8 must-clone #11 publishing/versioning + changelog diffs and #7 branch/version comparison (CLONE) · register §1.1 REJECT-SELF row (CR3 · CR5) |
| RFP-S32-006 | The low-code visual transform shall generate code **into a visible, editable cell** ("el código SIEMPRE es visible") — code may never be hidden behind the visual layer | VOY-32-006 | AC-32-006 | 32 · region E · transform node → generated cell | 08 §8 must-clone #4 typed transforms + per-node preview + expectations that fail builds (CLONE+AGENTIC) |
| RFP-S32-007 | `Convertir a dashboard` shall link to screen 11 keeping the live query binding; `Exportar HTML` / `Exportar IPython` shall render `spec-only · gap` until an export engine exists | VOY-32-007 | AC-32-007 | 32 · region J · `Convertir a dashboard` + export rows w/ gap chip | 08 §8 must-clone #9 variable-mediated widget wiring + #3 action types spine (undo + action types) |
| RFP-S32-008 | The compute picker shall offer personal compute and shared clusters (screen 20 targets) and label attach `spec-only · gap` — never showing attached compute that does not exist | VOY-32-008 | AC-32-008 | 32 · compute picker + `SIN COMPUTE` badge | research §2.1 "Serverless compute" row (`partial`/`MISSING`) · register §1.1 honest-status row |
| RFP-S32-009 | `Programar job` shall hand off to screen 19 and production job registration shall be **human-only** (agent may request, never register) — the rule rendered inside the affordance (`Programar job · solo humano`) | VOY-32-009 | AC-32-009 | 32 · region J · `Programar job · solo humano` | research §2.1 "Lakeflow Jobs + Table Update Triggers" row **MISSING** · register §1.5 human-only typed-confirm row (CR5) |
| RFP-S32-010 | The share dialog shall enforce RBAC (notebook roles inherit workspace scope); agent-drafted share requests route to `/v1/approvals` and REJECT-SELF is enforced in UI (hidden affordance) and service (fail-closed) | VOY-32-010 | AC-32-010 | 32 · region J · Share dialog + approvals route | 08 §8 must-clone #15 access grants + Request-access + Approvals inbox and #12 typed agent tool picker + confirm-before-write (CLONE) |
| RFP-S32-011 | The agent lane shall co-author via propose-code + explanation + citations, run cells only sandboxed + receipted, and obey the buffer restatement law — never claiming an unobserved result | VOY-32-011 | AC-32-011 | 32 · region F · agent proposals + sandbox receipts | research §2.1a notebook-adjacent rows (Genie Code family, Agent Bricks, Spark Declarative Pipelines) · VOY-UIUX-D-01 |
| RFP-S32-012 | Every write (cell edit, run, comment, version, publish, export, convert, share, job, delete) shall write a receipt to the ledger (15) with actor + lane; undo shall be a new receipt | VOY-32-012 | AC-32-012 | 32 · region K · receipt chain + `nb-version-revert` | register §1.1 receipts + forward-only undo row (CR2 · CR3) · RFP-NF-002 |
| RFP-S32-013 | Cells + versions are owned by this screen (O-39): 11's widget traceability cites + deep links here; the buffer restatement law (VOY-32-011) is the screen's operating law — **the agent cannot run unseen code** | VOY-32-013 | AC-32-013 | 32 · regions E/F · cell/version deep-link chips | adjudication O-39 (owner = 32; 11 cites + links) + buffer-restatement law |
| RFP-S32-014 | The Git panel shall support **repo folders** (notebooks organized in folders synced with the repo) — folder moves are receipted like any write, and folder state honestly reflects sync (`SIN PUSH` stays visible) | VOY-32-014 | AC-32-014 | 32 · region I · Git folders + `SIN PUSH` | register §4.2 adoption row (Databricks: Git folders / repo-organized notebooks) — ADOPT |
| RFP-S32-015 | Agent-proposed changes (cells, edits, comments) shall be accepted/rejected **per proposed change** with visible accept/reject affordances; acceptance is human-only (REJECT-SELF) | VOY-32-015 | AC-32-015 | 32 · region F · `Aceptar` / `Rechazar` (human-only) | register §4.2 adoption row (Databricks: accept/reject per proposed change) — ADOPT · register §1.1 REJECT-SELF row (CR3 · CR5) |
| RFP-S32-016 | `Exportar HTML` / `Exportar IPython` shall route through 21's export menu (O-31, export owner) instead of carrying their own export pipeline | VOY-32-016 | AC-32-016 | 32 · region J · export rows → 21's export menu | adjudication O-31 (export owner = 21) — one export menu, one receipt chain |

## §3 HITL gates

Checked adjudication §3 G-01…G-16: no G-row assigns 32 a dedicated gate beyond the global AC-AG-003
law; the binding gates here are VOY-32-005/009/010/015 (human-only publish, job registration, share,
per-change acceptance). Human-only verbs:

| Gate | Human-only verb (solo humano) | REJECT-SELF site (×2) | Queue type (14) | Ruling source |
|---|---|---|---|---|
| Version publish | `Publicar versión · solo humano` (region G — marker inside the affordance, never prose-only) | UI: hidden for the proposing agent · service: refused fail-closed + denial receipt | publish proposal = `action_execution` (live enum); the human publish is direct + receipt | VOY-32-005 · AC-AG-003 |
| Per-change acceptance | `Aceptar` / `Rechazar` per proposed change (region F) | acceptance human-only; the agent's accept attempt is refused (denial receipt) | none — human decision + receipt | VOY-32-015 |
| Production job registration | `Programar job · solo humano` (in-affordance marker) — agent may request, never register | agent registration attempt = fail-closed denial receipt | registration request may queue as `action_execution`; registration itself is 19's human hand-off | VOY-32-009 |
| Share | Share dialog RBAC (region J) | agent-drafted share requests route to `/v1/approvals`; REJECT-SELF hidden-affordance + fail-closed service | `action_execution` (live enum) via 14 | VOY-32-010 |
| Convert | `Convertir a dashboard` (region J) — deep-links 11 keeping the live query binding | agent may propose; 11's binding truth is never duplicated here | none — convert writes a receipt (VOY-32-012) | VOY-32-007 |
| Export | `Exportar HTML` / `Exportar IPython` (region J) | agent-issued export refused fail-closed | 21's governed export menu (O-31) | VOY-32-007/016 |

Denied calls emit no lineage but do write denial receipts. Nothing auto-publishes; timeout →
`expired` receipt. Delete (notebook/cell/version) writes a receipt like any write (VOY-32-012); no
delete verb on this screen is ever agent-driven.

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01).** Agent lane: co-authors cells via propose-code + explanation +
citations, runs permitted cells sandboxed + receipted, drafts edits/comments, requests job
registration, drafts share requests — never accepts its own change, never publishes, never
registers production jobs, never runs unseen code. Human lane: the same artifacts plus the
human-only power set (publish, accept, register, share, convert). Every action documents both lanes
or is labeled `solo humano` **inside the affordance** (never prose-only); both lanes write the same
receipt shape (actor, lane, before/after, policy verdicts, undo handle) into ledger 15. Zero
model-brand strings (VOY-UIUX-D-02): cell assistance runs on **LLM (configurable, System
Settings)**.

**Buffer restatement law (VOY-32-011 / VOY-32-013) — binding, verifiable.** The agent cannot run
unseen code: every agent claim about a run is a restatement of what the sandbox receipt says; a
receipt that disagrees with the message is a defect.

**Gap markers that MUST render verbatim** (RFP-00 §1.7; cleared only by the RFP-04 honesty audit):

| Marker (verbatim) | Where it renders | Truth basis |
|---|---|---|
| `spec-only · gap` (whole `/v1/notebooks` backend plane: cell engine, version store, sandbox runtime, jobs) | every module region + inspector | annex §9 — designed, not built; register classes `partial`/`MISSING` |
| `spec-only · gap` on Python/Scala/R execution scope (SQL → `live` engine) | region E run-control scope pills | VOY-32-002 — never an execution claim the engine cannot honor |
| `spec-only · gap` on `Exportar HTML` / `Exportar IPython` until an export engine exists | region J export rows | VOY-32-007 — honesty before O-31 routing |
| `spec-only · gap: scheduler not implemented (storage-only)` + standard clause `target: Kestra via PKG-W1 adapter (not shipped) · flows created disabled: true · trigger-enable = approval item` on the `Programar job` path | region J | O-23 (19 sole scheduler authority) — 32 hands off, never implies a firing cron |
| `spec-only · gap` on compute attach | compute picker + `SIN COMPUTE` | VOY-32-008 — never showing attached compute that does not exist |
| `resultado desconocido ≠ 0` on error outputs | region E outputs | VOY-32-003 — never a fabricated success (N-02 analogue, 09 §8 cited) |
| `SIN PUSH` / `SIN COMPUTE` / `agent-drafted comment — awaiting human review` | regions D/H/I | VOY-32-001/004/014 — honest-status law |
| `[inferred]` / `[unverified]` on illustrative language counts, execution counters, diff contents | regions D/E/G | annex §10 — never presented as measured |

`[unverified]`/`[inferred]` are never the sole basis of a §2 row (all rows rest on register/
benchmark/adjudication evidence).

## §5 Screen-specific non-functional rows

| RFP ID | Non-functional obligation (shall) | Binding | Verification / evidence |
|---|---|---|---|
| RFP-S32-017 | **The agent shall never run unseen code**: no agent run executes code not restated into the visible buffer first, and no agent message/receipt may claim a result the sandbox run did not return | VOY-32-011 / VOY-32-013 · AC-32-011 | adjudication buffer-restatement law (O-39) · receipts-or-it-did-not-happen |
| RFP-S32-018 | All 32 routes SHALL be tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403) and permission-filtered views SHALL never leak existence of unauthorized notebooks | RFP-NF-008 · annex §7 tenant rule | 13/09 specs · register §1.2 Palantir-match row |
| RFP-S32-019 | Degraded behavior SHALL fail closed: no run, no publish, no export without policy verdicts; unknown ≠ 0 — error/missing data renders `resultado desconocido ≠ 0` / `STALE`, never `OK` or a fabricated success; sync state stays honest (`SIN PUSH` visible) | VOY-32-001/003/012 / AC-32-003 · RFP-NF-001 · N-02 (09 §8, cited) | annex §6 state matrix · CR3/CR5 honest-status evidence |
| RFP-S32-020 | Sandbox execution SHALL be isolated per run with a receipt and honest execution scope (SQL → `live`; Python/Scala/R → sandbox `spec-only · gap`), and the compute picker SHALL never show attached compute that does not exist | VOY-32-002/008/011 / AC-32-002 · RFP-NF-008 | annex §7 matrix · register §1.1 honest-status row |

## §6 Out of scope / owned elsewhere (O-row deep links — never a second state machine)

- **O-39 / 11** — cells + versions are owned by **this screen** (VOY-32-013); 11's widget
  traceability cites + deep-links here and keeps no duplicated version store. `Convertir a
  dashboard` keeps **11's live query binding** (VOY-32-007) — 32 never re-implements the binding.
- **O-23 / 19** — scheduler + production job registration authority: `Programar job` hands off to
  19 (VOY-32-009); 32 renders no firing cron and keeps 19's canonical gap string on the path.
- **O-31 / 21** — governed outbound export (masking + expiry + usage audit) = **21**'s export menu;
  `Exportar HTML` / `Exportar IPython` route through it (VOY-32-016) — no per-screen export pipeline.
- **20** — compute targets (personal compute + shared clusters) live in 20's plane; the picker
  references them and labels attach `spec-only · gap` (VOY-32-008).
- **09** — AEGIS policy classes + cell sovereignty + N-02 (`unknown ≠ 0`, cited never restated).
- **08** — CRUCIBLE eval-gate truth; any eval shown here is cited, never a second eval gate.
- **O-06 / 24** — tool-call/policy-trace row = 24's one shared read-only component; 32 embeds it.
- **14** — the sole approval queue: agent-drafted share requests (and publish/job-registration
  proposals) live there as `action_execution` (live enum); 32 renders `PENDING` chips + deep links.

## §7 Traceability completeness

Programmatic count of distinct `VOY-32-*` IDs in the annex (2026-12-16): **16** —
`VOY-32-001 … VOY-32-016` (each with its `AC-32-*` twin, 16 of 16).

**All 16 covered** (RFP-S32-001…016 bind VOY-32-001…016 one-to-one; zero uncovered). §5 NF rows bind
to VOY-*/AC-* or RFP-NF-* IDs; no §2 row lacks a VOY-* binding and no obligation with a missing
binding ID was smuggled into §2.
