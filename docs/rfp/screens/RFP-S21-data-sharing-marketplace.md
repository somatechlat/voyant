# RFP-S21 — Sharing & Marketplace (shares · clean rooms · capsules · Web-Data catalog)

**Chapter ID:** RFP-S21 · **Bound spec (normative annex):** `docs/design/screens/21-data-sharing-marketplace.md`
**Bound mockup:** `docs/design/mockups/21-data-sharing-marketplace.html` + the ex-06f Web-Data catalog
visual `docs/design/mockups/06f-scraper-data-hub.html` (annex visual, kept per SCREEN-PRUNE P-03)
**Pillar:** Pillar 9 — Distribution & parity (RFP-SCOPE §1: release gates, receipt export, listings
lifecycle, export semantic modes) · also touches Pillar 1 (receipts, REJECT-SELF) and Pillar 4
(Web-Data data-hub content, re-homed).
**PKG/M milestone:** PKG-X (X3 sharing + interop export) · **M7** per RFP-00 §5 (lead ruling
2026-12-16: RFP-00 §5 was corrected to the implementation plan's M7 — PKG-X ships last, with the
full gate suite; the earlier "M5" draft placement is superseded).
**Status:** `draft · pending user approval gate` — NO CODE before user approval (RFP-00 §1 law 8).
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style, verifiable, traceable) · RFP-00 §2 conventions.

---

## §1 Scope binding (single-owner per adjudication)

This chapter owns, per `docs/design/research/2026-12-16-overlap-adjudication.md`:

- **O-31 — governed outbound export contract.** Masking + expiry + usage audit is THE platform
  export contract, specified once here; the shared export executor is `spec-only · gap` and named
  once (annex §10). Non-owners (03/11/25/30/31/32) route their exporters through this contract; the
  scraper evidence surface stays **06e/06** (deep link only).
- **O-32 — install / capsule grant-request flow.** The install dialog on THIS screen drives **07**'s
  grant-request flow over the live anchor `POST /capsules/install`; installing never grants
  permissions. The re-homed Web-Data catalog (ex-06f) renders this same dialog (SCREEN-PRUNE P-03).
- **O-38 — publish queue split (one queue per artifact class, never two).** Template catalog +
  publish is **06b's** (deep link "Use template → 06b"); the artifact marketplace (capsules · Data
  Apps) publish queue is THIS screen's. One publish queue per artifact class — never a second.
- **P-03 merge (SCREEN-PRUNE):** `06f-scraper-data-hub` content is absorbed here; every
  `VOY-UIUX-F-06F-01…08` / `AC-06F-001…010` ID is re-homed **unchanged** (annex §1.2/§14) and gets a
  §2 row below.

What this screen does NOT own (deep links, §6): clean-room creation = **31** (O-33, read-only
guarantee card here) · install approval decisions = **14** (O-11 sole queue) · agent fleet/grants
lifecycle = **07** · receipts ledger/undo = **15** (O-13) · template publish = **06b** (O-38) ·
scheduler firing = **19** (O-23) · policy authoring = **09** (O-16).

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S21-001 | Outbound and inbound share cards shall render consumer, shared objects, masking (`customer_id` → hash, `email` → drop), row filters (`region = Sierra`), expiry and status `DRAFT`/`LIVE`/`REVOKED` | VOY-21-001 | AC-21-001 | `21 · region F · outbound shares row` + `21 · inspector · consumer/objects/masking/row filter/expires` | `V3` Databricks OpenSharing share surface — benchmark §2.1 Delta-Sharing row `MISSING` (register §3 must-match) |
| RFP-S21-002 | The inspector shall render a per-share policy trace (`pii.finance → masked`, `jurisdiction(EC) ∧ export → no cross-border`) with per-rule `PASS`/`FAIL` and the named verifying component | VOY-21-002 | AC-21-002 | `21 · inspector · Policy trace rows [PASS]` | benchmark §2 Unity Catalog governance + peer masking/policy surfaces (annex §11) |
| RFP-S21-003 | The clean-room panel shall state `k-anonymity ≥ 50` and aggregate-only outputs and shall never render raw participant rows to any principal | VOY-21-003 | AC-21-003 | `21 · region G · clean rooms card · output solo agregados` | `CR6` Databricks clean rooms gate CODE not OUTPUT — k-anonymity release wins (register §4) |
| RFP-S21-004 | Marketplace capsules shall show UPTP schema status, publisher and tools count; `Install` shall open the grant-request flow (07) and never grant permissions by itself | VOY-21-004 | AC-21-004 | `21 · region H · capsule row [Install]` + subtitle `instalar = solicitud` | `CR4` §1.4 install-as-grant-request (Octoparse N/A, Databricks Apps raw grants); register §4.2 Marketplace packaging pick (`V1` Foundry) |
| RFP-S21-005 | Every consumer read of a share shall be recorded in the usage audit and be reachable from `Usage`/`Audit` with actor, object and timestamp | VOY-21-005 | AC-21-005 | `21 · region F · row [Usage] [Audit]` + `Usage report` | benchmark §2.1 System tables (audit) `partial` (annex §11) |
| RFP-S21-006 | `Revoke`, capsule publish and consumer credential/token issuance shall be `human-only` (solo humano) with typed confirmation | VOY-21-006 | AC-21-006 | `21 · tool-sheet [Revoke] [Publish capsule]` | benchmark §0 dual-drive law (secrets/irreversible = human-only); `CR5` human-only typed-confirm releases (register §1.5) |
| RFP-S21-007 | The agent lane shall draft shares with mandatory masking and a stated expiry; a draft missing either shall be rejected at draft time with nothing persisted | VOY-21-007 | AC-21-007 | `21 · Assistant overlay · voyant.share.draft transcript` | `CR4` agent-built artifacts with HITL gates (register §1.4); dual-drive law (register §1.1) |
| RFP-S21-008 | All share, clean-room and marketplace backend bindings shall render `spec-only · gap` honesty labels; no affordance may imply a live share API | VOY-21-008 | AC-21-008 | `21 · mono subtitle` + `10` gap-label bands | honesty-markers law (RFP-00 §1 law 7); `CR6` honesty posture |
| RFP-S21-009 | Every state transition (`DRAFT → LIVE`, `LIVE → REVOKED`, draft deletion) shall write a receipt to ledger 15; undo is a new inverse receipt | VOY-21-009 | AC-21-009 | `21 · region F` transitions + `Inbox · Updates & receipts` | register §1.1 receipts + forward-only undo (zero of 10 studied surfaces show a receipt ledger — CR2/CR3/CR7) |
| RFP-S21-010 | KPIs and usage counts shall be computed only from verified feeds; missing data renders `unknown` — never `0`, never a fabricated number | VOY-21-010 | AC-21-010 | `21 · region E · KPI strip` (`breaches 90d`) | register §1.1 honest status semantics (`unknown ≠ 0`, N-02 — O-45) |
| RFP-S21-011 | REJECT-SELF shall be enforced twice on share publish/revoke/install approvals: affordance hidden for the requester and service DENY `fail-closed` with denial receipt | VOY-21-011 | AC-21-011 | `21 · row [Approve]` + `Inbox · grant-request [Approve]` | register §1.1 REJECT-SELF ("no vendor hides the affordance or denies self-approval anywhere" — CR3/CR5) |
| RFP-S21-012 | The nine-state matrix (annex §6) shall be honored; `unknown`/`stale` shall be visually distinct from `empty` and `complete`; no share transition renders optimistically | VOY-21-012 | AC-21-012 | all `21` regions (state rendering) | register §1.1 honest status semantics (vendors render optimistic defaults — CR3/CR5) |
| RFP-S21-013 | The Open-protocol interop panel shall render the recorded decision, the recipient connect string and the recipient usage audit; both lanes may request an export (same receipt shape) and every export writes a receipt | VOY-21-901 | AC-21-901 | `21 · interop panel · [Exportar share]` + `share://andes-sales-agg` | benchmark §2.1a OpenSharing interop (Linux Foundation) row `gap` (annex §11); `V3` OpenSharing "no account required to consume" |
| RFP-S21-014 | The open-protocol decision shall be recorded as a `human-only`, receipted decision (agents propose, never record) and the interop engine shall render `spec-only · gap` end-to-end | VOY-21-902 | AC-21-902 | `21 · interop panel · decisión + RECEIPT band` | same row `gap`; dual-drive law (register §1.1) |
| RFP-S21-015 | Partner Connect shall offer one-click integration setup that auto-provisions tokens/connections under a `human-only` provisioning gate (REJECT-SELF twice) with one receipt per resource | VOY-21-903 | AC-21-903 | `21 · Partner Connect mini-panel · [Conectar partner]` | benchmark §2.1 Marketplace / Partner Connect row (annex §11); `CR4` credentials-human-only (register §1.4) |
| RFP-S21-016 | The marketplace shall render Data Apps as versioned cards (dataset/scraper packaged as an app) with honest status; the marketplace as a whole is labeled `spec-only · gap` | VOY-UIUX-F-06F-01 | AC-06F-001 | `21 · Web-Data catalog (06f annex visual) · Data Apps cards` | register §4.2 Marketplace packaging pick (versioned products, drafts, install counts — `V1` Foundry); `CR4` |
| RFP-S21-017 | Install shall be a grant request (human approves requested tool grants before the app can act); agents never approve their own requests; revoke/uninstall is typed-confirmed and receipted | VOY-UIUX-F-06F-02 | AC-06F-002, AC-06F-010 | `21 · catalog card [Install]` + `07` grant dialog + uninstall typed-confirm | `CR4` §1.4 install-as-grant-request; `V3` raw-grants contrast (register §1.4) |
| RFP-S21-018 | Publishing shall be agent-draft → `human publish`, versioned, with the draft's provenance lane visible on the version | VOY-UIUX-F-06F-03 | AC-06F-003 | `21 · catalog · [Publish] [Version history]` | `CR4` agent-built scrapers with HITL (Octoparse auto-starts, zero gates — register §1.4); `V1` drafts/versioned products |
| RFP-S21-019 | The MCP panel shall render exactly `GET /mcp-gateway/tools/list` (unpermitted tools invisible), bind the agent principal to the tenant, and render the agent model as governed configuration only (D-02) | VOY-UIUX-F-06F-04 | AC-06F-004 | `21 · catalog · Integrations MCP panel · [Connect agent]` | benchmark §2.1a Unity Gateway tool-catalog row `partial` (annex §11, shared with 24); `V4` Unity AI Gateway |
| RFP-S21-020 | The REST panel shall present real `/v1/scrape/*` calls with Bearer auth + `X-Tenant-ID`, token names only (never a real token) | VOY-UIUX-F-06F-05 | AC-06F-005 | `21 · catalog · REST API · curl · start a scrape run` | `CR4 cr4_05` one task console carries run+status+next-run (API parity); register §1.4 credentials row (secrets human-only) |
| RFP-S21-021 | Exports shall offer the model-declared formats (JSON · CSV · Excel · XML · JSONL · Parquet) and label scheduled/auto delivery `spec-only · gap` (no executor exists) | VOY-UIUX-F-06F-06 | AC-06F-006 | `21 · catalog · Export formats chips` | register §4.2 Export semantic modes pick (mirror / incremental / truncate-on-snapshot — `V1` Foundry → 02/21); O-31 |
| RFP-S21-022 | Scraped data shall carry lineage edges + receipts like any ingestion, linkable from every app and export row | VOY-UIUX-F-06F-07 | AC-06F-007 | `21 · catalog card · lineage notes` + `21 · export rows` | register §1.1 receipts + `V2` trace→lineage (register §4.2 trace pick) |
| RFP-S21-023 | The screen shall render grant-pending, app-degraded, export-failed, denied-403 and empty-marketplace states per annex §6 with no optimistic rows | VOY-UIUX-F-06F-08 | AC-06F-008, AC-06F-009 | `21 · state rendering` (all catalog + share regions) | register §1.1 fail-closed + honest status (CR3/CR5); `CR4` |

## §3 HITL gates (release gates — solo humano)

| Gate | Human-only verb | REJECT-SELF site (hidden affordance + service DENY + denial receipt) | Queue type (14) | Binding |
|---|---|---|---|---|
| Share publish (`DRAFT → LIVE`) | `Approve` row / inbox `Approve` — publish is a human transition the agent may never perform on the human's behalf | row `Approve` (actor == drafter) · inbox `Approve` (requester == approver) | `data_export`-class (share carries data) | VOY-21-006/011 · AC-21-006/011 · annex §12 `human-only` nodes |
| Share revoke | `Revoke` (typed confirm "revoke") | not applicable — agent lane has no revoke affordance at all | — | VOY-21-006 · AC-21-006 |
| Consumer credential/token issuance | credential issuance form (secrets never rendered) | agent call → service DENY + denial receipt | `grant_change` (§5 enum, `spec-only · gap` + interim `tipo pendiente` chip) | VOY-21-006 · annex §8/§9 |
| Capsule publish | `Publish capsule` (validated UPTP draft) | agent-draft stays `pending publish`; agent never publishes | `grant_change` | VOY-UIUX-F-06F-03 · AC-06F-003 |
| Install (grant request) | human approval of the requested `execute:tool:<name>` grants — install NEVER auto-grants | inbox `Approve` hidden for the requesting agent principal | `grant_change` | VOY-21-004 · VOY-UIUX-F-06F-02 · AC-21-004/AC-06F-002 |
| Clean-room job exposing a new output | `human-only` approve clean-room job (aggregate-only fixed; raw rows denied to every principal) | agent coordinates jobs within grants; never approves exposure | `data_release` (§5 enum, `spec-only · gap`) | VOY-21-003 · AC-21-003 |
| Open-protocol decision | recorded `human-only` (agents propose, never record) | REJECT-SELF twice (VOY-21-902) | `policy_change`-class | VOY-21-902 · AC-21-902 |
| Partner Connect provisioning | `Conectar partner` auto-provisioning under human-only gate, one receipt per token/connection | agent prepares integration; provisioning DENY'd (REJECT-SELF twice) | `grant_change` | VOY-21-903 · AC-21-903 |

Cross-cutting gates that touch this screen: **G-04** — multi-approver is NOT functional
(`required_approvers_count` = 1): no "awaiting co-approval" display may appear on share/install
items (one `pending` chip + deep link 14). **G-15** — undo authority is human per 15's matrix
(AC-15-007); every undo on this screen is a new inverse receipt, never a silent revert. **T-05** —
the API-side requester≠approver compare in `apps/approvals/services.py` is a REQUIRED implementation
item; no surface may claim "enforced API-side" as current fact.

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01):** the agent lane (Assistant overlay + shared Inbox) drafts shares with
mandatory masking + expiry, proposes clean-room jobs, drafts usage narratives and creates install
grant requests; the human lane authors the identical artifact schema and holds every release verb
(publish, revoke, credentials, install approval). One receipt shape both lanes (actor, lane,
before/after, policy verdicts, undo handle) in ledger 15. REJECT-SELF is enforced twice on every
release gate. Unpermitted tools are invisible (fail-closed); DENY is terminal per call.
**VOY-UIUX-D-02:** zero model-brand strings — the MCP panel renders the agent model as governed
configuration ("LLM (configurable, System Settings)").

**Gap markers that MUST render on this screen:**

- `spec-only · gap` on every share/clean-room/marketplace binding (no verified backend) and on the
  whole interop engine + Partner Connect provisioning engine (VOY-21-008/901/902/903).
- `spec-only · gap` on scheduled/auto export delivery — the shared executor (O-31) is named once
  and unshipped; the scraper-side `/v1/scraper/v2/exports` is CRUD-only records.
- **80-vs-82 tool catalog discrepancy honesty (RFP-00 §6):** the MCP panel source line renders the
  verified inventory (`80 tools verificados`, `07 §9`) and labels the benchmark-register "82 tools"
  line `[unverified]` — the discrepancy stays visible until the catalog is pinned from
  `GET /mcp-gateway/tools/list` at implementation (flagged in 24's honesty register too).
- `ingest.web.archive` payload defect (`{url}` vs `urls` list) stays labeled `spec-only · gap`
  (unshipped).
- The `breaches 90d` KPI renders `unknown` when the policy feed is unreachable (never `0`).
- Interop/Partner-Connect mockup figures are `[unverified]` and may never be a requirement's sole
  basis; the install semantics note ("instalar una capsule NUNCA otorga permisos por sí mismo")
  stays rendered in the subtitle/footnote.

## §5 Screen-specific non-functional rows

| RFP ID | Non-functional row | VOY-* / anchor | Evidence / binding |
|---|---|---|---|
| RFP-S21-N01 | Export execution shall fail closed: no masked/expired/audited export contract ⇒ no export path; consumers are scoped by the share's masking + row filters at read time | VOY-21-001/005 (O-31) | fail-closed law (RFP-00 §1 law 5); register §1.1 |
| RFP-S21-N02 | Tenant binding on every route (`X-Tenant-ID` ↔ JWT; mismatch → 403 `tenant-binding` card, cross-tenant ids → 404/403, never a leak) | VOY-21-012 · AC-06F-009 | RFP-NF-008 permission-filtered views; annex §8 |
| RFP-S21-N03 | Permission-filtered marketplace/usage views shall never leak the existence of unauthorized shares or capsules | VOY-21-005 | RFP-NF-008 (Palantir match row) |
| RFP-S21-N04 | Every console action here shall have a CLI verb and an agent (MCP) verb — install/export/revoke verbs included | VOY-UIUX-F-06F-04 · VOY-21-901 | RFP-NF-009 parity law (Pillar 9) |
| RFP-S21-N05 | Policy-store outage renders the fail-closed banner and denies installs, grants and MCP calls (no optimistic grant/tool rows) | VOY-UIUX-F-06F-08 · AC-06F-008 | 09 AC-AG-005; honest-gaps register |
| RFP-S21-N06 | Usage-report export is an immutable artifact + receipt (no undo); permission `read:shares` reads are invocation-audited | VOY-21-005/009 | receipts law (RFP-00 §1 law 6) |
| RFP-S21-N07 | WCAG 2.2 AA: status pills = icon + label + text (never color-only), policy-trace lines expose full text to screen readers, targets ≥ 24×24 CSS px | VOY-21-012 | RFP-NF-006 · annex §13 |

## §6 Out of scope / owned elsewhere (deep links, never a second state machine)

| Capability | Owner | This chapter shows |
|---|---|---|
| Clean-room creation (O-33) | **31** | read-only guarantee card + deep link |
| Template catalog + publish (O-38) | **06b** | deep link "Use template → 06b"; artifact publish queue only |
| Install approval decisions + sole queue (O-11) | **14** | this screen creates the item; 14 decides |
| Agent fleet / grant lifecycle (O-02/O-42) | **07** | install = 21 dialog over 07's flow (`POST /capsules/install`, live anchor) |
| Receipts ledger + undo (O-13/O-15) | **15** | receipts referenced, never re-rendered |
| Policy authoring (O-16) | **09** | policy-trace verdicts consumed (AEGIS `live` evaluation) |
| Scheduler firing (O-23) | **19** | no scheduling affordance here; export delivery gap string |
| Scraper evidence surface (O-31 split) | **06/06e** | export rows deep-link the Runs evidence surface |
| Spend measurement (O-07/O-08) | **24** (agent/LLM) · **20** (compute) | no spend composer here |

## §7 Traceability completeness

Programmatic count of the annex `docs/design/screens/21-data-sharing-marketplace.md`: **23
requirement-register VOY-\* IDs** (VOY-21-001…012 · VOY-21-901…903 · re-homed
VOY-UIUX-F-06F-01…08) and **25 AC IDs** (AC-21-001…012 · AC-21-901…903 · AC-06F-001…010;
VOY-UIUX-F-06F-02 binds two ACs). The annex also cites the shared platform IDs VOY-UIUX-D-01 /
VOY-UIUX-D-02 (bound in §4 here and in RFP-00 §1) and its own doc ID VOY-UIUX-F-21.

**All 23 covered** by §2 rows RFP-S21-001…023 (…; zero uncovered). The 8 re-homed 06F IDs are
covered by RFP-S21-016…023 with their `VOY-UIUX-F-06F-*` / `AC-06F-*` IDs unchanged, per
SCREEN-PRUNE P-03. Every row binds a VOY-* and its AC-*; obligations without a VOY-* anchor are
reported as flags in the REPORT, never silently added as rows.
