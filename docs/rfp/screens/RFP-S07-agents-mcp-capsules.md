# RFP-S07 — Agents · MCP · Capsules (control center · provisioning · grant studio · tools · capsules)

- **Chapter ID:** RFP-S07 (`docs/rfp/screens/RFP-S07-agents-mcp-capsules.md`)
- **Bound spec (normative annex):** `docs/design/screens/07-agents-mcp-capsules.md` — the annex
  carries the full text (§1.2 register `VOY-UIUX-F-07-08…012` + §11 traceability
  `VOY-UIUX-F-07-01…07`); this chapter carries the verifiable shall-rows (RFP-00 §2).
- **Bound mockup (visual contract):** `docs/design/mockups/07-agents-mcp-capsules.html` —
  provisioning flow stepper (J3) · lattice + tool catalog · effective-permission simulator ·
  break-glass · Grant Studio · REJECT-SELF rail · bilingual strings.
- **Pillar:** RFP-SCOPE-APPROVED §1 — **Pillar 2 (Agent platform)**.
- **PKG/M milestone:** **M3 · PKG-A/Ax** (agent platform + A2A) — gate: AI agents w/ per-agent
  permission model (RFP-00 §5).
- **Status:** `draft · pending user approval gate` (RFP-00 §7) · ISO/IEC/IEEE 29148:2018 ·
  honesty markers inherited from the annex are binding (RFP-00 law 7).

---

## §1 Scope binding

**Owns (per `2026-12-16-overlap-adjudication.md` §2):**

- **O-02 — the effective-permission simulator** (`before / after` diff of tool grants), the single
  permission-diff surface of the platform.
- **O-03 — per-agent tool lifecycle** (install · enable · suspend · version · kill-switch) with
  **G-02** per-agent suspend owner and **G-03** J3 activation approval.
- **O-42 — capsule install = grant request**: UPTP marketplace installs are governance events
  (typed, scoped, expirable grants), never downloads.
- The Agent Control Center (definition · preview · session debugging), Provisioning Studio
  (`PASO 4 DE 7 · GRANTS` stepper), Grant Studio (typed per-agent grant picker + Check access),
  Tools tab / tool catalog (`Tools (80)` · `/mcp-gateway`), break-glass grant, MCP Playground,
  and the bilingual ES/EN surface strings.
- Agent platform requirements `VOY-UIUX-F-07-01…12` (annex §1.2 + §11 rows).

**Deep-links instead of owning (never a second state machine):**

| Seam | Owner | This screen shows |
|---|---|---|
| Decisions queue (**O-11**) | **14** | Grant/install/activation items land in 14 with J3/J4 semantics (§3) |
| Receipts + undo (**O-13**) | **15** | Every grant diff + lifecycle action carries a receipt deep link |
| Tool-call trace (**O-06**) / spend (**O-07**) | **24** | Session debugging deep-links the tool-call trace + spend ledger rows |
| Session replay/forensics (**O-05**) | **01** | `Session replay → 01` from the control center |
| Eval gates for activation | **08** | Activation/upgrade decisions cite 08 verdicts (evidence-only; the decision stays here, G-03) |
| Credential binding | **02** bind / **09 §6** policy | Tool auth values are masked; binding is human-only |

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S07-001 | The Agent Control Center shall render agent definition, preview and session debugging as data, and where tool-enablement state is missing the capabilities row renders `unavailable` — never a guessed permission state | VOY-UIUX-F-07-01 | AC-07-001 | 07 · control center region · "Agent" definition + inspector | Palantir 08 §5 Agent Stack (definition · preview · session debugging) — CLONE+AGENTIC (sessions replay includes the agent's context) |
| RFP-S07-002 | The Provisioning Studio's typed tool picker shall open the permission diff (before → after) with the REJECT-SELF gate the moment an ungranted tool is selected — grants are explicit, never implicit | VOY-UIUX-F-07-02 | AC-07-003, AC-07-011 | 07 · "Provisioning flow · J3" + "PASO 4 DE 7 · GRANTS" + "Diff · before → after" | Palantir 08 §5 Chatbot Studio config tabs + typed tool picker — CLONE+AGENTIC (eval-gated activation is our edge — verified Palantir gap, `08 §9`) |
| RFP-S07-003 | Grant Studio shall render the effective-permission simulator (Antes · n tools → Después · n tools) with human-readable deny reasons, and a grant change shall show BEFORE/AFTER in the inspector with the reason and receipt | VOY-UIUX-F-07-03 | AC-07-002, AC-07-008 | 07 · "Effective-permission simulator · before / after" · "Antes · 12 tools / Después · 9 tools" | Palantir 08 §7 granular policy builder + Check access + access graph — CLONE+AGENTIC (governs *agents* first, simulator in front) |
| RFP-S07-004 | The Tools tab shall require typed confirmation before every write-class tool call executes — plain confirm is never sufficient for destructive classes | VOY-UIUX-F-07-04 | AC-07-014 | 07 · tools list · destructive-class confirm | Palantir 08 §5 typed tool picker + confirm-before-write — CLONE+AGENTIC (stricter: permission-gated at the gateway, unpermitted = invisible) |
| RFP-S07-005 | The Approvals surface (consume side) shall show J3 grant/install decisions where APPROVE is offered only to a human principal different from the requester and REJECT-SELF refusals are shown as denial receipts | VOY-UIUX-F-07-05 | AC-07-002, AC-07-003 | 07 · approval cards · "REJECT-SELF" / "Motivo (mín. 20 chars)" | Palantir 08 §7 Request access + Approvals inbox — CLONE+AGENTIC (single-rejection semantics + batch rules → policy) · register §1.1 REJECT-SELF row (CR3 · CR5) |
| RFP-S07-006 | MCP Playground shall bind to the REAL gateway only; on gateway timeout the inspector renders a fail-closed card with reason + retry — never a guessed tool result | VOY-UIUX-F-07-06 | AC-07-001 | 07 · "Tool catalog · /mcp-gateway" | Palantir 08 §5 MCP Inspector — CLONE (must bind to the *real* gateway, see §4 gap markers) |
| RFP-S07-007 | Capsules + UPTP marketplace: every install is a **grant request** (O-42) — delegated break-glass grants expire and require dual approval; a capsule never gains tool access by download alone | VOY-UIUX-F-07-07 | AC-07-007, AC-07-009 | 07 · "Break-glass grant" · "Grant" cards | Palantir 08 §5 pro-code agents / code repo templates — CLONE+AGENTIC (install is a grant request, not a download) |
| RFP-S07-008 | The tool-grant picker shall make every grant explicit, scoped, expirable and previewed before it takes effect; ungranted tools stay invisible — never greyed | VOY-UIUX-F-07-08 | AC-07-011 | 07 · Grant Studio · typed grant rows | Palantir 08 §7 granular policy builder (CLONE+AGENTIC) · CR5 per-agent permission model |
| RFP-S07-009 | Publish of an agent definition or capsule shall be **policy-blocked on provenance**: incomplete provenance or a plan violating a provenance/compile-time policy block (mask/RLS/class) is refused before execution with the blocking policy named and a receipted DENY | VOY-UIUX-F-07-09 | AC-07-012 | 07 · publish card · policy-block chip | CR5 — compile-time policy blocks in plan (Databricks/Palantir) · exceeds-register §1.4 policy-row |
| RFP-S07-010 | Execution shall follow plan → execute with a **pre-flight risk rating** rendered to the human before `execute`; risky steps route to the approval gate and cannot run unattended | VOY-UIUX-F-07-10 | AC-07-013 | 07 · plan card · risk rating | register §4.2 #2 plan-before-execute with per-step risk rating (IOMETE adoption) → 07/06c/26 |
| RFP-S07-011 | Every write-class tool call shall require confirm-before-write (typed confirmation for destructive classes) before it executes; an unconfirmed write never executes | VOY-UIUX-F-07-11 | AC-07-014 | 07 · tool call confirm rail | register §4.2 #2 staged actions (V2) · Palantir confirm-before-write |
| RFP-S07-012 | A guardrail verdict of `ASK` class shall interrupt the agent in-flight mid-run and route that step to a human decision; the interrupted agent's own continue affordance is hidden and refused (REJECT-SELF) | VOY-UIUX-F-07-12 | AC-07-015 | 07 · in-flight interrupt card · "REJECT-SELF" | register §4.2 #4 Databricks ASK-class guardrail adoption → 07 (exceeds — interrupt, not post-hoc scoring) |

## §3 HITL gates

Interim rule for enum-extension types (adjudication §5, `spec-only · gap` until shipped): render
`action_execution` + a visible `tipo pendiente` chip — never silently mis-typed. REJECT-SELF is
enforced TWICE everywhere (affordance hidden from requester + service DENY with denial receipt);
the API-side guard is a **REQUIRED implementation item (T-05), never claimed "done"**.

| Gate | Human-only verb | REJECT-SELF site | Queue request_type |
|---|---|---|---|
| G-03 J3 activation approval (agent/capsule enablement, per-agent tool activation) | `Activate` / `Approve` (in 14 — human principal only, G-03) | activation card: requester-agent's approve affordance hidden + service DENY (AC-07-003/006, AC-AG-003) | `grant_change` (`spec-only · gap` + interim chip) |
| G-02 per-agent suspend owner | `Suspend agent` (named human owner) | agent self-suspend affordance hidden + DENY | `action_execution` (live enum) |
| J3 grant/install item (O-02 simulator diff · O-42 capsule install) | `Grant` (typed · scoped · expirable) | Grant Studio diff card: drafting agent's approve hidden + DENY (AC-07-003/008/009/011) | `grant_change` (`spec-only · gap` + interim chip) |
| G-03 break-glass delegated grant | `Approve break-glass` — **dual approval** (second distinct human) | break-glass card: self-approval affordance hidden + DENY with receipt (AC-07-003/007) | `grant_change` (`spec-only · gap` + interim chip) |
| J4 confirm-before-write (destructive tool classes) | typed confirmation (`09 §7` semantics) | agent write affordance for destructive classes hidden + DENY (AC-07-014) | `action_execution` (live enum) |
| J4 `ASK`-class interrupt continuation | `Allow continue` (human decision on the interrupted step) | interrupted agent's continue affordance hidden + DENY (AC-07-015) | `action_execution` (live enum) |
| J4 destructive-delete gate (delete agent/capsule/grant) | typed-confirm destructive delete (`09 §7`) | agent delete affordance hidden + DENY with denial receipt (AC-07-005/009) | `action_execution` (live enum) |

## §4 Dual-drive + honesty obligations

**Both lanes per action class (VOY-UIUX-D-01):**

| Action class | Human lane | Agent lane | Receipt / enforcement |
|---|---|---|---|
| Read agent state | control center + simulator | `agents.list` granted tools | one state both lanes (AC-07-001/008) |
| Request a grant | Grant Studio diff → 14 | agent drafts grant requests only | permission-diff receipt (AC-07-002/011) |
| Activate / install | J3 approval (14) | NEVER (AC-07-003/006/009) | activation receipt (O-42) |
| Execute tool calls | typed confirm rail | granted tools + confirm-before-write + `ASK` interrupt | tool-call trace in 24 (O-06) |
| Suspend / kill | G-02 owner action | NEVER | suspension receipt |
| Publish definition/capsule | publish card + provenance policy | agent drafts; policy-block pre-execution | receipted DENY (AC-07-012) |

**Mandatory gap markers on this screen (render verbatim; honesty law, RFP-00 law 7):**

1. **Shipped MCP Playground gap (07 §10) — RESOLVED 2026-12-16** (pre-fix record kept: the shipped
   Playground bound **unmounted `/mcp/…` routes + a static `MCP_TOOLS` array** — it had to be
   re-pointed to the real gateway (`/mcp-gateway`) as a REQUIRED wiring fix, and until then its
   rows rendered `spec-only · gap` / `simulated` badges, never a real tool result): the Playground
   now binds `/mcp-gateway/tools/list|call` only (guessed fallbacks deleted) and fail-closes with
   reason + receipt + retry on deny/timeout/5xx — never a guessed tool result
   (`dashboard/src/views/view-mcp.ts` · `e2e/tool-sheet-mapping.spec.ts` 13/13). **Follow-up\n   RESOLVED 2026-12-16** (pre-fix record kept: the agent tool picker (`view-agents*.ts`) rendered\n   the static `MCP_TOOLS` array and its `toolmap.gap.staticCatalog` chip stayed open until the\n   picker re-pointed): the picker now binds `GET /mcp-gateway/tools/list` as its **only** row\n   source — deny/unreachable/5xx fails closed with reason + retry + zero rows (never a guessed\n   tool list) — and the static `MCP_TOOLS` array is deleted entirely\n   (`dashboard/src/views/view-agents-base.ts` · `e2e/tool-sheet-mapping.spec.ts` 15/15).
2. **`skill.execute` is mostly simulated** (`simulated` badge; `echo` of config) and
   `ai.generate|match` = **deterministic keyword scoring · zero LLM** — never rendered as live AI.
3. **`grant_change` request_type is enum-extension `spec-only · gap`** until shipped — interim
   rule (§3) applies (never silently mis-typed).
4. **Tool enablement state gaps render `unavailable`** (AC-07-001) — never a guessed permission.
5. **REJECT-SELF double enforcement is REQUIRED at implementation** (T-05) — never stated as done;
   AC-AG-003 binds both enforcement sites.
6. **Eval-gated activation cites 08 verdicts as evidence only** — 08 is evidence-only (G-03); the
   decision stays human here and 08 never renders an approve affordance.

## §5 Non-functional rows specific to this screen

Rows bind annex ACs and platform NFRs (RFP-00 §4); no new `VOY-*` IDs are invented (RFP-00 §2).

| RFP ID | Non-functional obligation (shall) | Binding / evidence |
|---|---|---|
| RFP-S07-013 | Every route shall be tenant-scoped (`X-Tenant-ID` bound to JWT); a JWT↔tenant mismatch renders the hard 403 governance card with reason + request id | RFP-NF-008 · annex §7 tenant rule |
| RFP-S07-014 | SSO/API-token misbinding or gateway auth loss shall render the 403 governance surface with reason + request id — never an empty tool catalog | AC-07-004 · RFP-NF-008 · annex §7 fail-closed rows |
| RFP-S07-015 | Partnership/capsule disclosures shall carry the DPA (data-processing agreement) reference before any grant that exposes tenant data | RFP-NF-008 (no annex AC states the DPA disclosure — NFR-level binding) |
| RFP-S07-016 | `/tools` / `/capsules` 404s render `[unavailable]` + reason and bounded retry — never a fake catalog row | AC-07-001 · annex §7 honesty rows |
| RFP-S07-017 | Secrets/auth values of tools shall never render in any state; the catalog shows auth TYPE only (masked) | AC-07-010 · RFP-NF-003 · N-11 |
| RFP-S07-018 | Every grant/lifecycle action shall write a forward-only receipt (before/after + policy trace + lineage + undo handle); undo is a new receipt, and there is no undo tool | AC-07-002 · RFP-NF-002 (O-13, screen 15) |
| RFP-S07-019 | The surface shall be bilingual ES/EN with terminology parity on governance terms (grant · REJECT-SELF · break-glass) | RFP-NF-005 · annex §6 i18n row (ES-EC/EN) |
| RFP-S07-020 | Permission classes shall hold: grant/activate per `write:agents` + granted tools; break-glass dual-approval; suspend per G-02 owner; auditor read + export only | annex §8 matrix · RFP-NF-008 |

## §6 Out of scope / owned elsewhere (O-row deep links)

- **14 — decisions queue (O-11)**: J3/J4 items, interim `tipo pendiente` chips live there.
- **15 — receipts + undo (O-13)**: grant diffs, denials, and lifecycle receipts live there.
- **24 — tool-call trace (O-06) + agent spend (O-07)**: session debugging deep-links those rows.
- **01 — session replay/forensics (O-05)**: replay detail lives there.
- **08 — ML evals / CRUCIBLE**: evidence-only verdicts for activation decisions (G-03); no approve
  affordance on 08 surfaces.
- **02/28/09 §6 — credential lifecycle split (O-34)**: tool credential binding is human-only elsewhere.
- **09 §7 — typed destructive confirmation semantics**: this screen enforces, 09 owns the law.

## §7 Traceability completeness

Programmatic count (grep of `VOY-UIUX-F-*` requirement IDs in
`docs/design/screens/07-agents-mcp-capsules.md`): **12 unique IDs** — `07-01…12` (the §11
traceability rows `07-01…07` + the §1.2 register rows `07-08…12`). **All 12 covered** by §2 rows
RFP-S07-001…012 (one row per ID; zero uncovered). Binding of `07-01…07` to their covering ACs is
an **explicit interpretation** (the annex §11 table maps these wave-1 rows to Palantir benchmark
sections rather than to AC ids), **re-pointed 2026-12-16 to the annex §14 register text** — the
first pairing stapled ids in list order, not semantic match (the defect class the batch-RB lead
review fixed in `06b/06c/06d`; pre-fix pairing kept on record: `F-07-01→AC-07-001 (definition-state
honesty) · F-07-02→AC-07-002 · F-07-03→AC-07-007 · F-07-04→AC-07-008 · F-07-05→AC-07-005+AC-07-006 ·
F-07-06→AC-07-003 · F-07-07→AC-07-004`). Text-verified binding per annex register text:
F-07-01→AC-07-001 (tool-state honesty — never a guessed permission) · F-07-02→AC-07-003+AC-07-011
(REJECT-SELF gate + effective-delta preview) · F-07-03→AC-07-002+AC-07-008 (grant-change receipt +
simulator diff == backend) · F-07-04→AC-07-014 (typed confirmation) · F-07-05→AC-07-002+AC-07-003
(J3 REJECT-SELF + denial receipts) · F-07-06→AC-07-001 (real-gateway: renders exactly
`GET /mcp-gateway/tools/list`) · F-07-07→AC-07-007+AC-07-009 (break-glass review item +
install-as-grant-request). The register rows `07-08…12` bind exactly to `AC-07-011…015` per the
annex §1.2 table. All 15 annex ACs (`AC-07-001…015`) + shared `AC-AG-003` are bound in §2/§3/§4/§5
(`AC-07-010` lives on RFP-S07-017 — its secrets law is that row's verbatim obligation;
`RFP-S07-015`'s DPA disclosure has **no annex AC** and stays NFR-bound).
Shared law IDs `VOY-UIUX-D-01/D-02` are platform law (RFP-00 §2), covered by the §4 dual-drive
matrix and the master-level audit rows, not re-counted per screen. **RESOLVED 2026-12-16** (report, not
silent scope — pre-fix record kept: the real-gateway binding of `VOY-UIUX-F-07-06` was unshipped
(§4 gap marker 1) and the Playground's live tool results rendered `spec-only · gap` until the
REQUIRED re-point landed): the shipped Playground now binds `/mcp-gateway/tools/list|call` only —
guessed fallbacks deleted — and deny/timeout/5xx render the fail-closed card (reason + receipt +
retry), proven `e2e/tool-sheet-mapping.spec.ts` 13/13. The fail-closed criterion is **AC-07-001**
("renders exactly" the gateway's truth); the pre-fix text attributed it to AC-07-003 (REJECT-SELF)
— that twin is re-pointed.
