# CR7 — CDP Market Competitive Screen Study (screen 30)

**Scope:** mainstream CDP market screen study for `30-customer-data-platform.md` (spec of record).
Companion to the Databricks/Palantir study (separate agent) — this doc covers the mainstream CDP
lane: **Twilio Segment · Adobe Real-Time CDP · Salesforce Data 360 (Data Cloud) · mParticle**, with
a watchlist note for Bloomreach/Tealium.
**Research date:** 2026-12-16 — all claims from live web fetches on this date (vendor docs, help,
trailhead, product pages). Never memory.
**Method:** websearch → webfetch of product/docs pages → screenshot extraction (10 UI images
downloaded and **actually viewed**, `cr7_01`..`cr7_10`, evidence cited per vendor).
**Honesty markers:** `[unverified]` = not confirmed by a fetched page this pass; `[inferred]` =
analytic inference from verified material. Vendor product names are fine; no model-brand strings.
Connector-count and throughput numbers are vendor marketing claims unless marked otherwise.

**Voyant anchors used below:** `VOY-30-001`..`VOY-30-012` (screen 30 requirement register),
`AC-AG-003 REJECT-SELF`, `VOY-UIUX-D-01` dual-drive, receipts ledger 15 (forward-only, undo = new
receipt), cell-level sovereignty + DSR clocks (LOPDP/GDPR, clock constants `[inferred]` pending
legal pinning).

---

## 1. Twilio Segment (CDP · Unify identity · Protocols · Engage audiences)

**Verdict:** the mainstream benchmark for identity-rule configuration and the destination catalog;
its lane is deterministic automation with admin guardrails — no human-approval merge gate, no
receipts ledger, no per-cell consent.

| Aspect | Human lane | Agent lane |
|---|---|---|
| Profile / 360 view | Unify Profile explorer: tabs Traits · Audiences · Events · Identities · Associated Accounts; each identity row carries its source and first-seen date ("From Mobile (segkicks) at Nov 15, 2019"). **Screenshot evidence:** `https://docs-resources.prod.twilio.com/82c79ffaf9a742f440fe4433edd8ae491eb1bbfa95c3f4ccf2eeaa704cc58b42.png` — viewed: Jane Doe profile, Identities tab, per-identifier provenance. | No agent profile view; Generative Audiences works over traits/events metadata, not over a profile explorer. |
| Identity resolution mechanics | Unify Identity Graph with flat matching logic (create / add / merge). Configuration is a **rule table**: identifier priority, value limits (e.g. `user_id` 1-ever, `anonymous_id` 5/weekly), blocked values (regex/exact). Rules importable between spaces; editable only by Workspace Owner / Identity Admin. **Screenshot evidence:** `https://docs-resources.prod.twilio.com/8b5585e1641bc116ef0aa1f8ecf9cb0da36b4e3ce855545ac406093e57ab1cfc.png` — viewed: "Identity Rules Set Up" dialog, Priority/Identifier/Value Limit/Blocked Values table + Import. Merges are automatic per rules — **no per-pair review queue**; Insights surfaces drops ("ID value blocked", "Profile merge limit exceeded"; system default merge limit 100). Unmerge-as-inverse-operation: `[unverified]` — no unmerge UI found in fetched docs. | No agent-proposed merges. Merge Protection is an algorithmic safeguard ("priority trust algorithm"), not a proposal/approval loop. |
| Audience builder | Engage Audiences: no-code builder over events, traits, computed traits, SQL traits, audience memberships; time windows (`within`, `in between`); Linked Audiences over warehouse data. | **Generative Audiences** ("Build with AI"): 20–300 char NL prompt → generated conditions the human reviews and can edit before save; Business tier; workspace owner must accept terms. Assistive draft only — human saves/activates. |
| Activation destinations | Vendor claim "700+ integrations" (Twilio Engage product page, their words) `[vendor claim, unverified count]`. Destinations catalog + Profile API. Conversation Memory is itself a destination (profile → conversation context). | Same catalog; no agent-driven connector provisioning found `[unverified]`. |
| Consent / DSR handling | **Built-in (Business tier):** Consent Management = consent object per event, consent categories mapped to destinations, routing enforcement; Consent Preference Updated event writes consent to the Profile (source of truth for Engage enforcement). CMP capture is integrated (OneTrust wrapper or custom) — capture is external, enforcement is Segment. DSR: User Deletion and Suppression "regulations" (`SUPPRESS_WITH_DELETE`, `DELETE_ONLY`, `SUPPRESS_ONLY`, `UNSUPPRESS`) from workspace Settings > End User Privacy or Public API (5 000 userIds/call); Deletion requests tab shows per-destination status; forwarding to a named downstream list (warehouses, S3, plus ~16 streaming destinations per docs) but **"cannot guarantee that data is deleted from downstream destinations"**. Device-mode destinations bypass suppression. No statutory-clock UI found `[unverified]`. | No agent role in consent or deletion found. Conversation Memory docs warn deletion must be requested separately in each system — cross-system erasure is not automatic. |
| Audit / undo / receipts | Protocols (add-on): Tracking Plan → violations (missing/invalid properties) → schema controls (block/omit, quarantine-forward blocked events); Violations pages + digests. Delivery Overview exposes `FILTERED_BY_END_USER_CONSENT` events. No forward-only receipts ledger; no undo-by-new-receipt `[unverified]`; blocked events discarded (30-day retention of blocked events only). | No agent writes, so no agent receipts. |
| Agent / copilot surface | Generative Audiences is the only in-product generation surface found. "AI Copilot" spec docs are a **tracking spec for customers' copilots** (instrumenting conversations as data), not a platform agent. Predictive: Predictions (churn, purchase propensity, LTV) + Recommendations (next-best-item) precomputed into profiles/Profile API; Build & bring-your-own models. | Agent scope = draft audience conditions for human review. It cannot approve identity merges, change consent, or execute deletion — by absence of any such surface, not by a documented REJECT-SELF-style gate. |

**Screenshot evidence (this section):** both URLs above were downloaded and viewed on 2026-12-16
(`cr7_01` identity rules table; `cr7_02` profile explorer Identities tab).

---

## 2. Adobe Real-Time CDP (Experience Platform · Identity Service · Audience Builder)

**Verdict:** deepest identity-graph provenance UI and the strongest agentic story of the four — but
its agent surfaces are explicitly read-only or approval-wrapped, merges are automatic, and consent
is label/policy-based rather than per-cell.

| Aspect | Human lane | Agent lane |
|---|---|---|
| Profile / 360 view | Real-Time Customer Profile with tabs Detail · Attributes · Events · Audience membership · Identities; per-profile KPIs (Audiences 25 · Attributes 82 · Identities 6 in the sample); merge-policy banner ("Profile using merge policy Default Merge Policy"); Hub vs Edge data-location toggle; "Show AI generated content" toggle; AI insight widgets (Location · Personal details · Demographics · Loyalty). **Screenshot evidence:** `https://experienceleague.adobe.com/en/docs/experience-platform/profile/ui/media_12bd370034779d782835ae9fb84eca661a24c1aa1.png` — viewed: profile detail page as described. 2026 expansion: unstructured data (chat logs, audio, video, documents) joins the profile (vendor blog, 2026-04). | AI insight widgets render AI-generated summaries on the profile; toggleable. No agent editing of profile attributes found. |
| Identity resolution mechanics | Identity Service stitches via identity namespaces (Email, ECID, GAID, CRM ID, loyalty ID…) under **merge policies** (config: dataset precedence, stitching). **Identity graph viewer**: drag/zoom graph of linked identities; each **link** exposes first-established/last-updated timestamps plus the contributing dataset + batch ID; time slider replays how the graph grew; Identities table mirrors the graph; max 50 identities in viewer. **Screenshot evidence:** `https://experienceleague.adobe.com/en/docs/experience-platform/identity/features/media_11df9e44a3e72fb8dfd2d4420e8d5881a06578724.png` — viewed: ECID/Email/Phone/GAAD graph, Identities list of 5, right rail with Batch ID · Dataset name · Dataset ID · Schema name. Merges are automatic — **no human approval per merge**; unmerge `[unverified]` (no unmerge surface found; Data Hygiene handles deletion, not inverse merges). | No agent-proposed merges found. The graph viewer is a debugging/transparency surface, not a decision queue. |
| Audience builder | New Audience Builder (GA; old Segment Builder deprecated early 2027): Rule view / Code view / Profile view; Attributes + Events containers with named groups; rich time constraints; Audience properties panel with Qualified profiles vs **Estimated profiles** ("~0" until evaluated), Refresh estimate, access-label application, tags, evaluation method (Batch / streaming / Edge). **Screenshot evidence:** `https://experienceleague.adobe.com/en/docs/experience-platform/segmentation/ui/media_1dd2f68b3a073b5989830e14bf2e6829c545d1193.png` — viewed: empty rule canvas with Add field / Add group / Add event, estimate panel, undo/redo, "New Audience Builder" toggle. Also: PQL (Profile Query Language), audience composition, federated audience composition (warehouse-resident data), Audience Portal for central intake. | **Audience Agent** (AI Assistant sidebar): conversational audience exploration, size-change and duplicate-audience detection, anomaly detection; segment creation from NL described as coming soon in fetched slides `[capabilities rolling; current state unverified]`. **CX Enterprise Coworker** (agentic engine, 2026-12): goal → end-to-end workflow across Adobe + third-party systems "with built-in approvals, collaboration, and human oversight"; can build/refine/estimate/validate/publish audiences in NL; reachable from external AI chat clients. |
| Activation destinations | Destination counts are **inconsistent across Adobe pages**: docs page states "more than 60 destinations natively in the catalog"; marketing states "100+" and elsewhere "over 75". Recorded honestly — no single verified number. Categories: advertising, social, email, personalization, cloud storage, survey, agentic; custom destinations via SDKs; private destinations (Ultimate). | Real-Time CDP **MCP server (public beta)**: 18 tools across audiences, destinations, sources, identity, profile resolution — **strictly read-only**; "No data can be created, modified, or deleted through the MCP server"; remediation happens in the app. |
| Consent / DSR handling | Governance labels + policies (data usage labeling, access labels applied in Audience Builder — seen in `cr7_05`), sidebar Privacy Console · Policies · Audits · Data Hygiene (seen in `cr7_03`). Customer-data consent applied to agentic work ("governance that travels with the work" per Coworker page). GDPR/CCPA deletion via platform privacy service `[inferred from product family; not fetched this pass — unverified]`. No statutory-clock UI found `[unverified]`. | Agent work inherits user-level permissions/roles and consent governance (vendor wording). No agent consent changes or erasure. |
| Audit / undo / receipts | Identity-link provenance (batch/dataset per link) is the closest to receipts in this set; Audits sidebar item exists (scope `[unverified]`). No forward-only receipts ledger; Audience Builder has undo/redo for authoring only. | MCP server read-only → no writes to audit. |
| Agent / copilot surface | AI Assistant (sidebar, permission-gated), Audience Agent, Agent Orchestrator grouping purpose-built agents. **What it cannot do:** MCP tools cannot modify configuration; published agent scope for B2C is exploration + anomaly/duplicate detection (creation rolling out); who approves Coworker actions: "built-in approvals … human oversight" (vendor wording; enforcement detail `[unverified]`). | Predictive: Customer AI propensity models + look-alike audiences (vendor blog). |

**Screenshot evidence (this section):** `cr7_03`, `cr7_04`, `cr7_05` — URLs above, downloaded and
viewed 2026-12-16.

---

## 3. Salesforce Data 360 (Data Cloud)

**Verdict:** the most complete human-lane workbench (match + reconciliation rules, consolidation
metrics, calculated-insight canvas) and a fast-moving NL/agent segment lane — but identity is
batch-ruleset automation with no merge-approval gate and no documented unmerge.

| Aspect | Human lane | Agent lane |
|---|---|---|
| Profile / 360 view | Unified Individual (DMO) built by rulesets; Data Explorer to query unified profiles; Unified Link objects bridge unified → source records so "you can always track the origin of each piece of a unified profile back to its original source" (their docs). Unified profile = attributes + calculated insights + segment memberships. | Agents read unified profiles as grounding (structured grounding path); no agent profile-editing surface found. |
| Identity resolution mechanics | **Match rules** per field: Exact · Exact Normalized · Fuzzy - Low/Medium/High Precision; **reconciliation rules** per field (Most Recent · Most Frequent · Source Priority with ordered sources); ruleset per primary DMO (up to two rulesets per account `[per fetched Trailhead module]`); batch runs (initial within ~24 h, then daily) and real-time matching limited to exact criteria on name + email with real-time data graphs. **Screenshot evidence:** `https://res.cloudinary.com/hy4kyit2a/f_auto/fl_lossy/q_70/learn/projects/explore-data-cloud-core-functionality/unify-your-data/images/59a83f999db10dca3da5628292a58c36_kix.krbhq3cvc0gv.jpg` — viewed: "Configure Match Criteria" dialog, Data Model Object / Field / Match Method / Advanced Settings table, Fuzzy - Medium Precision dropdown. `https://res.cloudinary.com/hy4kyit2a/f_auto/fl_lossy/q_70/learn/projects/explore-data-cloud-core-functionality/create-an-insight/images/f7210c9a9885810080aaec9b2d896e3c_kix.futwh09pjz6x.png` — viewed: Resolution Summary (Total Unified Profiles 1.23K / 1.47K Source Profiles · Consolidation Rate 16% · Known/Anonymous split · Warnings tab). **No per-merge human approval** — rules run, then humans tune rules from consolidation metrics. Unmerge `[unverified]` — no unmerge surface found. | No agent-proposed merges found. Identity quality is positioned as an agent-quality prerequisite (wrong merges leak one customer's orders into another's agent answers — third-party commentary, `[inferred]`). |
| Audience builder | Segment canvas: Segment On (usually Unified Individual), Include/Exclude rules over direct attributes, related attributes, calculated insights, other segments; population counting; publish schedules; waterfall/nested segments; vector filters (Beta, "Is Similar To" operator). | **Einstein Segment Creation** (NL → draft segment + suggested attributes + reasoning; "Refine Segment", "Count Population", hand-off to canvas). **Data 360 Marketing Agent** (Agentforce panel, 2026-09 help): "Build a Segment by Describing It" — proposes standard/nested segments incl. calculated-insight filters; **it proposes a segment that you publish manually**; asks clarifying questions; scheduled refresh alternatives offered. Grounding via Einstein Data Prism (semantic metadata enrichment). |
| Activation destinations | Activation targets (Marketing Cloud, ad platforms, core CRM, webhooks/flows); zero-copy access to warehouse data; connector count "over 270 connectors" appears in third-party summaries `[unverified — secondary source; vendor number not confirmed this pass]`. | Agentforce actions (query/refresh/notify) documented in secondary sources; recommend-only start recommended by implementers `[secondary source]`. |
| Consent / DSR handling | Consent/privacy modeled in the data model (Individual / Contact Point consent objects) `[known product surface, not fetched this pass — unverified]`. Einstein Trust Layer (masking, secure retrieval, audit trail of prompts) governs agent grounding. No DSR statutory-clock UI found `[unverified]`. | Trust Layer audit trail is the agent audit surface; no agent consent/erasure powers found. |
| Audit / undo / receipts | Processing history per ruleset (matching + consolidation rates); Unified Link provenance chain; reportable calculated insights. No forward-only receipts ledger; no inverse-receipt undo `[unverified]`. | Trust Layer prompt audit trail (stored in Data 360 per fetched secondary source; primary detail `[unverified]`). |
| Agent / copilot surface | Agentforce + Data 360 is a **platform requirement**: Data 360 must be provisioned for all Agentforce use (Trust Layer + Data Library depend on it). Data 360 Marketing Agent builds segments conversationally. | **Can:** draft segments, answer grounded questions, propose schedules. **Cannot (documented):** it proposes and the human publishes; activation is a separate human step. **Who approves:** the acting user (permission sets gate segment creation). No REJECT-SELF-style proposer/approver split documented. Predictive: Einstein Studio build/BYOM models, propensity + LTV in data graphs, external model ingestion. |

**Screenshot evidence (this section):** `cr7_06`, `cr7_07`, `cr7_08` (below) — downloaded and viewed
2026-12-16. `https://res.cloudinary.com/hy4kyit2a/f_auto/fl_lossy/q_70/learn/projects/explore-data-cloud-core-functionality/create-an-insight/images/eb9cd045e416b5dbb8e028cfd90eff13_kix.vj87h9aedck1.jpg`
— viewed: Calculated Insights visual builder canvas, Unified Individual chained through three Join
nodes fed by Unified Link Individual / Individual / Case, join-type selector (Left/Right/Inner/Full),
field list with Individual Id and Key Qualifier fields.

---

## 4. mParticle (IDSync · Audiences · Oversight privacy · mParticle Agent)

**Verdict:** best-in-class identity audit trail (per-call before/after MPID logs) and the most
explicit propose-then-confirm agent discipline of the four — but no merge-approval gate, and its
DSR lane is API/forwarding-based with no statutory clocks.

| Aspect | Human lane | Agent lane |
|---|---|---|
| Profile / 360 view | Customer 360 / User Activity View: current identifiers, attributes, activity **plus a historical view of how the identity resolved over time**; consent state visible on the profile; composable-audience membership visible in Customer 360, User Activity View and Profile API. | mParticle Agent reads profile/event data only permission-gated, minimum-necessary, and only when the user supplies an mParticle ID for an individual lookup. |
| Identity resolution mechanics | IDSync: deterministic matching, configurable **identity strategies** (five documented, e.g. profile conversion) and identifier priority, configured with the account team; **Identity Resolution Logs** record every identity call with parent/child rows — per-identifier lookup operations with **before → after MPID** state (merge tracing). Identity Dashboard (coverage), Household Reach. **Screenshot evidence:** `https://docs.mparticle.com/images/guides/customer-360/identity/identity-logs/identity-logs-3.png` — viewed: parent row (Jan 9 2025 · Web · Login · 3 identifiers · Create 2 / Update 1 · resolved MPID · Known) with child rows Customer ID Create, Email Create, IDFV Update showing initial vs resulting MPID. **No per-merge human approval**; unmerge `[unverified]` (logs show what happened; no inverse operation found). | No agent-proposed merges. Agent's identity use is read-only diagnostics. |
| Audience builder | Real-time Audiences (criteria editor: identity, location, cart, events, attributes) + **Composable Audiences** (warehouse SQL, deterministic) + **Hybrid** (warehouse membership matched to CDP profiles); audience sizes shown are actual sizes unless sampling is chosen; drag/drop grouping in the composable builder. | **mParticle Agent** (GA 2026-10; EU 2026-11): NL goal → proposed real-time audience definitions (incl. audience groups), proposal reviewable/refinable in conversation; explicit approval required before save. Cannot create Composable Audiences, cannot edit/replace/deactivate/delete saved audiences, cannot restructure groups. |
| Activation destinations | Vendor claim "300+ native integrations" (agentic-platform page, their words) `[vendor claim, unverified count]`; outputs configured per audience; Match Boost / Household Reach / Audience Expansion applied in the standard workflow. | Agent **cannot** create/change/remove connections. It can "Save & Activate" an audience at save time (activation of the audience itself); connecting an audience to an output remains manual. |
| Consent / DSR handling | **Built-in:** Data Privacy Controls — GDPR purposes (workspace-defined) + CCPA `data_sale_opt_out`; `consent_state` per profile (immutable per state; changes are replaces); **Consent Filters** gate which profiles reach which audience outputs (Only Forward / Do Not Forward; workspace default or per-output). **Screenshot evidence:** `https://docs.mparticle.com/images/guides/platform-guide/consent-filters/consent-filters-list.png` — viewed: Oversight › Privacy › Consent Filters table (CCPA consent applied to 6 output configurations; GDPR Default tagged Workspace Default, applied to All). DSR: **OpenDSR API v3** (access · portability · erasure), dashboard at Privacy › Data Subject Requests, status callbacks with expected completion time (processing + 48 h), erasure **forwarding** to named partners (Amplitude, Mixpanel, Braze, AppsFlyer, Branch, Kochava, Blueshift, warehouse…) with per-partner forwarding status; **cannot guarantee partner fulfillment**; download links valid 7 days. No statutory-clock UI found `[unverified]`. | Agent cannot change consent or execute DSRs (no such tool documented). |
| Audit / undo / receipts | Identity Resolution Logs (parent/child, before/after MPID) + DSR forwarding status per partner are the audit surfaces. No forward-only receipts ledger; no undo-by-new-receipt `[unverified]`. | Every agent action is a **proposal** with attached reasoning, applied only on explicit human confirmation ("The agent proposes, you decide"); read-only until confirm. |
| Agent / copilot surface | mParticle Agent: explore data (catalog metadata, aggregate trends, coverage), inspect audiences, build real-time audiences/groups, work with Predictions (create Future Behavior; recommend Future Behavior / Similar Customers / Best Offering; interactive target-range chart). **Cannot:** modify or delete existing resources, manage connections, activate to destinations, edit saved audiences. **Who approves:** the operator, explicitly, per proposal — the closest market analogue to Voyant's human gate, though proposer/approver separation (REJECT-SELF) is not documented. | Predictive: Predictions (Future Behavior, Similar Customers, Best Offering); "Calculation Readiness" pre-assessment. |

**Screenshot evidence (this section):** `cr7_09`, `cr7_10` — URLs above, downloaded and viewed
2026-12-16.

---

## 5. Watchlist — Bloomreach · Tealium

Not covered in this pass (time-boxed). **No claims made** — treat every capability question about
both vendors as `[unverified]` until a follow-up screen study. Known scope questions for the
follow-up: Bloomreach Engagement (CDP + orchestration + merchandising AI) and Tealium Audience
Stream + consent (Tealium has historically led on consent orchestration `[unverified]`).

---

## Voyant 30 competitive matrix

| Capability | Voyant 30 (spec of record) | Segment | Adobe | Salesforce | Verdict |
|---|---|---|---|---|---|
| Identity merges with human approval | VOY-30-002: agent proposes candidates with evidence diff; `Aprobar merge` human-only, REJECT-SELF (affordance hidden + service fail-closed) | Automatic rule-table merges; no approval queue (cr7_01) | Automatic namespace stitching + merge policies; no approval queue (cr7_03) | Batch rulesets (match + reconciliation); no approval queue (cr7_06) | **Voyant leads** — no mainstream CDP ships a propose/approve merge gate |
| Unmerge-as-receipt | VOY-30-003: `Unmerge` = inverse operation recorded as a new forward-only receipt | `[unverified]` — none found | `[unverified]` — none found (graph shows link history only) | `[unverified]` — none found (Unified Link preserves provenance but no inverse op) | **Voyant leads** — market shows history/audit, not reversible merges |
| Cell-level sovereignty | VOY-30-001: per-attribute provenance + freshness + consent; `REVOKED` cells leave activation + exports | Consent per profile/category; no per-cell sovereignty | Governance labels/policies + per-link provenance; consent not per-cell | Field reconciliation + link provenance; consent in separate objects `[unverified]` | **Voyant leads** — nearest is Adobe labels + link provenance |
| DSR statutory clocks | VOY-30-007/008: LOPDP/GDPR countdowns first-class UI, human-only erasure, per-destination propagation receipts; clock constants `[inferred]` | Regulations + deletion status table; no clocks; downstream unguaranteed | Privacy surfaces exist; no clock UI found `[unverified]` | Not found `[unverified]` | **Voyant leads** — market ships status tables, not statutory countdowns |
| Receipts ledger | VOY-30-010 + ledger 15: every write receipts, actor lane, undo handle; forward-only | Protocols violations + Delivery Overview events; no ledger | Link provenance + Audits item (scope `[unverified]`) | Processing history + Trust Layer prompt trail | **Voyant leads** — unified receipt shape across both lanes is unique |
| Dual-drive parity | VOY-UIUX-D-01 + VOY-30-009: same artifact schema both lanes; agent-drafts/human-decides enforced | Generative Audiences = assistive draft (human saves) | Coworker = goal-driven with "built-in approvals"; MCP read-only | Marketing Agent proposes, human publishes | **Parity trending** — market converges on propose/confirm; Voyant's differentiator is the enforcement contract (REJECT-SELF, denial receipts), keep it explicit in RFP demos |
| Connector breadth | VOY-30-005: connector classes only (email ESP · ads · CRM · webhook · SMS); no connector backend (`spec-only · gap`) | 700+ integrations `[vendor claim]` | 60+ per docs / 100+ per marketing (inconsistent) | 270+ `[unverified secondary]`; mParticle 300+ `[vendor claim]` | **Gap** — must-build vs partner-program decision (see RFP) |
| Real-time scale | Profile API `< 50 ms` is a design goal `[unverified]`; no serving layer | Real-time audiences (vendor claim) | Edge/streaming segmentation + batch; edge/Hub split in UI (cr7_04) | Streaming calculated insights + real-time data graphs (exact-match only) | **Gap** — pin the real-time matrix (see RFP) |
| Predictive scores | None on 30 today; anchor is screens 26/08 (registry/serving) | Predictions + Recommendations into profiles | Customer AI propensity + look-alikes | Einstein Studio build/BYOM, propensity/LTV in data graphs | **Gap** — scores as first-class audience criteria via 26/08 (see RFP) |

---

## RFP deltas

Concrete scope items the RFP must add to screen 30 (numbers only where sourced):

1. **Connector adapter program vs open-protocol integration.** Market catalogs: 700+ `[vendor
   claim]`, 300+ `[vendor claim]`, 60+ (Adobe docs) / 100+ (Adobe marketing — inconsistent), 270+
   `[unverified secondary]`. Voyant ships connector **classes** (VOY-30-005) with no backend. The
   RFP must decide: (a) a partner/adapter program with a certification contract, or (b) open-
   protocol ingestion/egress (SP/SSO-style federation) so partners self-integrate — and pin which
   classes (email ESP · ads · CRM · webhook · SMS) ship in wave 1. Distinguish capture-side
   integration (CMP/SSO patterns, as Segment delegates consent capture) from enforcement-side.
2. **Predictive scoring via screens 26/08.** All four vendors make scores (propensity, churn, LTV,
   next-best) first-class **audience criteria** surfaced on the profile. Add to 30: score fields on
   profiles/audiences with `[inferred]` honesty markers (VOY-30 §10 parity), computation owned by
   26 (registry/serving) and 08 (agentic), `Calcular` accepting score predicates.
3. **Real-time matrix + Profile API SLOs.** Market splits batch / streaming / edge (Adobe
   evaluation-method selector seen in `cr7_05`; Salesforce real-time insights limited to exact
   matching; mParticle real-time resolution). RFP must pin per-capability latency targets for
   `GET /v1/profile/{id}` (the `< 50 ms` figure stays a design goal `[unverified]` until tested),
   audience recompute cadence, and streaming vs batch activation — with the degraded/offline
   fail-closed rules (VOY-30-012) stated as acceptance criteria.
4. **DSR statutory clocks + per-destination erasure receipts — pin the law.** The market has DSR
   machinery (Segment regulations + deletion status table; mParticle OpenDSR v3 + forwarding
   status) but **no statutory countdown UI** and explicit non-guarantees downstream ("cannot
   guarantee that data is deleted from downstream destinations" — Segment; same for mParticle
   partners). RFP must: legally pin the clock constants (currently `[inferred]` GDPR 30 d · LOPDP
   15 d), require per-destination propagation receipts with failure surfacing (VOY-30-008,
   AC-30-008), and require device-mode-style bypass classes to be enumerated and blocked, not
   silently exempt (Segment precedent: device-mode data bypasses suppression).
5. **Identity-merge UX depth (clone the market's provenance patterns) + approval gate.** Adopt:
   Segment's per-identifier source + first-seen provenance (`cr7_02`) into VOY-30-001's attribute
   table; Adobe's link-level batch/dataset provenance + timeline replay (`cr7_03`) into the
   inspector's `Ver lineage`; Salesforce' Resolution Summary (consolidation rate, known/anonymous
   split, warnings — `cr7_07`) as an honest KPI band alongside the illustrative `97.2% match`
   (which stays `[unverified]` mock data). Keep — and demo in every RFP response — the parts the
   market lacks: agent-proposed merges with evidence diff + human approval (VOY-30-002),
   REJECT-SELF, and unmerge-as-inverse-receipt (VOY-30-003).

**Secondary RFP notes:** (a) agent-boundary documentation as a deliverable — mParticle's published
"agent boundaries" list and Adobe's read-only MCP contract are now market artifacts; Voyant should
ship the same boundary table for `voyant.cdp.*` tools with denial-receipt behavior specified; (b)
consent capture delegation (CMP integration) vs built-in capture is an explicit RFP choice —
Segment delegates capture and enforces routing, mParticle stores consent_state and filters outputs,
Adobe governs by labels; Voyant's per-cell consent (VOY-30-001) exceeds all three but must state how
external CMPs feed it; (c) segment-size honesty: Adobe distinguishes Estimated vs Qualified
profiles and mParticle defaults to actual sizes — `Calcular` (VOY-30-004) should label computed
vs estimated the same way.

---

## Evidence log (screenshots downloaded and viewed, 2026-12-16)

| ID | Vendor · surface | URL | Shows |
|---|---|---|---|
| cr7_01 | Segment · identity config | `https://docs-resources.prod.twilio.com/8b5585e1641bc116ef0aa1f8ecf9cb0da36b4e3ce855545ac406093e57ab1cfc.png` | Identity Rules Set Up dialog — priority/identifier/value-limit/blocked-values table + space import |
| cr7_02 | Segment · profile explorer | `https://docs-resources.prod.twilio.com/82c79ffaf9a742f440fe4433edd8ae491eb1bbfa95c3f4ccf2eeaa704cc58b42.png` | Profile Identities tab — per-identifier source + first-seen date |
| cr7_03 | Adobe · identity graph | `https://experienceleague.adobe.com/en/docs/experience-platform/identity/features/media_11df9e44a3e72fb8dfd2d4420e8d5881a06578724.png` | Graph viewer — linked nodes, link timestamps, batch/dataset provenance rail |
| cr7_04 | Adobe · profile 360 | `https://experienceleague.adobe.com/en/docs/experience-platform/profile/ui/media_12bd370034779d782835ae9fb84eca661a24c1aa1.png` | Profile detail — merge-policy banner, Hub/Edge toggle, AI insight widgets, counts |
| cr7_05 | Adobe · audience builder | `https://experienceleague.adobe.com/en/docs/experience-platform/segmentation/ui/media_1dd2f68b3a073b5989830e14bf2e6829c545d1193.png` | Rule/Code/Profile views, estimate panel, access labels, evaluation method |
| cr7_06 | Salesforce · match rules | `https://res.cloudinary.com/hy4kyit2a/f_auto/fl_lossy/q_70/learn/projects/explore-data-cloud-core-functionality/unify-your-data/images/59a83f999db10dca3da5628292a58c36_kix.krbhq3cvc0gv.jpg` | Configure Match Criteria — DMO/field/match-method table incl. Fuzzy precision options |
| cr7_07 | Salesforce · resolution summary | `https://res.cloudinary.com/hy4kyit2a/f_auto/fl_lossy/q_70/learn/projects/explore-data-cloud-core-functionality/create-an-insight/images/f7210c9a9885810080aaec9b2d896e3c_kix.futwh09pjz6x.png` | Consolidation rate 16%, unified vs source profiles, known/anonymous split |
| cr7_08 | Salesforce · insights canvas | `https://res.cloudinary.com/hy4kyit2a/f_auto/fl_lossy/q_70/learn/projects/explore-data-cloud-core-functionality/create-an-insight/images/eb9cd045e416b5dbb8e028cfd90eff13_kix.vj87h9aedck1.jpg` | Visual Insights Builder — Unified Individual join chain, join-type selector |
| cr7_09 | mParticle · consent filters | `https://docs.mparticle.com/images/guides/platform-guide/consent-filters/consent-filters-list.png` | Oversight › Privacy › Consent Filters — per-output + workspace-default filters |
| cr7_10 | mParticle · identity logs | `https://docs.mparticle.com/images/guides/customer-360/identity/identity-logs/identity-logs-3.png` | Parent/child identity-call rows with before/after MPID on Update |

**Key text sources (fetched 2026-12-16):** Twilio docs — identity-resolution onboarding/settings,
Unify FAQs, Generative Audiences, Consent Management overview/configure/FAQ, User Deletion and
Suppression, Protocols overview/schema controls/FAQ. Adobe — identity graph viewer guide, Real-Time
Customer Profile UI guide, Audience Builder UI guide, RTCDP MCP (beta) guide, Audience Agent
slides, CX Enterprise Coworker blog (2026-12-02), RTCDP innovations blog (2026-04-20),
aam-to-rtcdp destinations note, RTCDP activation page. Salesforce — Trailhead unify-your-data +
create-an-insight + identity rulesets module, Data 360 Marketing Agent help page (2026-09-22),
Einstein Segment Creation help/release notes, Agentforce×Data 360 Trailhead modules. mParticle —
IDSync/Identity Resolution Log docs, Data Privacy Controls, Consent Filters, OpenDSR API v3,
DSR Forwarding, mParticle Agent overview/FAQ/build-audiences/data-and-privacy, agentic platform
page, changelog entries 2026-10-13 / 2026-11-24 / 2026-12-14.
