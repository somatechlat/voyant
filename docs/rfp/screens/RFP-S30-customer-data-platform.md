# RFP-S30 — Customer Data Platform

**Chapter ID:** VOYANT-RFP-S30-2026-12-16 · **Bound spec (normative annex):**
`docs/design/screens/30-customer-data-platform.md` · **Bound mockup:**
`docs/design/mockups/30-customer-data-platform.html` · **Pillar:** RFP-SCOPE §1 Pillar 8 — Verticals B
(CDP 30: identity-merge approval + unmerge-as-inverse-receipt, per-cell consent sovereignty, DSR
statutory clocks + erasure receipts, predictive scores as audience criteria, Profile API SLOs) ·
**Package/milestone:** PKG-V5 SecOps + CDP vertical · M6 (RFP-00 §5).
**Status:** `draft · pending user approval gate` (RFP-00 §7) · **Compliance:** ISO/IEC/IEEE 29148:2018
· **Laws:** VOY-EXC-LAW-01/02 · VOY-UIUX-D-01 dual-drive · VOY-UIUX-D-02 LLM-agnostic · fail-closed ·
receipts or it did not happen · honesty markers permanent. IDs agree with the annex (RFP-00 §0).

---

## §1 Scope binding

**Owns (per adjudication `docs/design/research/2026-12-16-overlap-adjudication.md` `identity_merge`
queue + DSR clocks + VOY-30-001 per-cell consent).** This screen owns: **per-cell consent
sovereignty** (VOY-30-001 — every attribute declares provenance + freshness + consent; a `REVOKED`
cell leaves every activation AND every export), **identity resolution with agent-proposed merges and
human approval** — the merge approval queues in 14 as an **`identity_merge`**-class item
(`spec-only · gap` until the enum ships; interim rule per adjudication §5: the item renders
`action_execution` + a visible `tipo pendiente` honesty chip, never silently mis-typed) —
**unmerge as inverse receipt** (VOY-30-003), and the **DSR statutory clocks** (VOY-30-007) with the
human-only `Ejecutar borrado` + **per-destination erasure receipts** (VOY-30-008). Documents cited as
identity/DSR evidence render as doc id + receipt only — parse/extraction/PII treatment is **25**'s
(O-40, VOY-30-015).

**Deep links instead of duplicates.** 09 = consent/DSR case + sovereignty policy store (`Ver 09`) ·
14 = sole approval queue (`identity_merge` class) · 15 = receipts ledger · 21 = governed outbound
export contract (O-31 — activation/exports route through it) · 26 + 08 = predictive-score computation
(scores are consumed as criteria only) · 25 = document evidence owner (O-40).

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S30-001 | Customer 360 shall render every attribute with provenance + freshness + consent status (cell-level sovereignty), `REVOKED` cells excluded from activation/exports | VOY-30-001 | AC-30-001 | 30 · region D · Customer 360 table + SOVEREIGNTY receipt note | CR7 (register §1.6 EXCEED: "every attribute = provenance + freshness + consent; REVOKED cell leaves activation AND exports") — per-category consent is the market's best, ours is per **cell** |
| RFP-S30-002 | Identity resolution shall list agent-proposed merge candidates with an evidence diff; `Aprobar merge` shall be human-only (REJECT-SELF) | VOY-30-002 | AC-30-002 | 30 · region E · merge candidates + `Aprobar merge` | CR7 ("unmatched by any mainstream CDP" — no merge gate anywhere) · register §1.6 |
| RFP-S30-003 | `Unmerge` shall be the inverse operation recorded as a new forward-only receipt | VOY-30-003 | AC-30-003 | 30 · region E · `Unmerge` row `recibo r-8812` | CR7 (no unmerge in market — mParticle logs only) · register §1.1 receipts + forward-only undo row |
| RFP-S30-004 | Audiences shall render the segment rule, size, last computation and destinations; `Calcular` shall apply the consent filter | VOY-30-004 | AC-30-004 | 30 · region F · Audiences rows + `Calcular` | benchmark §2.1a CustomerLake "infinity campaigns" class **MISSING** → governed surface here |
| RFP-S30-005 | Activation connectors shall be named as classes (email ESP · ads · CRM · webhook · SMS) and `Activar`/`Conectar` shall be human-only | VOY-30-005 | AC-30-005 | 30 · region G · connector chips + `Conectar` | CR7 (CDP market activation deltas) · register §1.4 credential human-only law (AC-06-007) |
| RFP-S30-006 | Real-Time Profile API keys shall be shown once, usage-metered, and `Crear clave`/`Revocar` shall be human-only | VOY-30-006 | AC-30-006 | 30 · region H · Profile API + `Crear clave`/`Revocar` | benchmark §2.1a "Real-Time Profile API" **MISSING** · register §3 must-match (CR7 delta 3: pin SLOs in RFP §5) |
| RFP-S30-007 | The consent & DSR panel shall run statutory clocks (LOPDP/GDPR) with visible countdown and deep-link `09` | VOY-30-007 | AC-30-007 | 30 · region I · DSR rows `queda 12 d de 30` + `Ver 09` | CR7 (register §1.6: market shows status tables + explicit downstream non-guarantees) · exceeds §1.1 sovereignty + statutory DSR clocks row |
| RFP-S30-008 | `Ejecutar borrado` shall be human-only, propagate to all destinations and write a forward-only receipt **per destination** | VOY-30-008 | AC-30-008 | 30 · region I · `Ejecutar borrado` | CR7 (register §1.6: "the market's non-guarantee becomes our evidence") · register §1.1 sovereignty row |
| RFP-S30-009 | The agent lane shall propose merges/segments/campaigns within grants and never approve its own request (AC-AG-003 REJECT-SELF) | VOY-30-009 | AC-30-009 | 30 · region K · propuesta agente + REJECT-SELF note | register §1.1 dual-drive + REJECT-SELF rows (CR2–CR5) |
| RFP-S30-010 | Every write shall emit a receipt to the shared ledger (15); undo shall be a new receipt | VOY-30-010 | AC-30-010 | 30 · region K · receipt chain | register §1.1 receipts row (CR2 · CR3 · CR7 — "zero of 10 studied surfaces show a receipt ledger") · RFP-NF-002 |
| RFP-S30-011 | Consent changes (`Editar consentimiento`) shall be human-only and propagate to every downstream destination | VOY-30-011 | AC-30-011 | 30 · region D · `Editar consentimiento` | 08 §8 must-clone #10 inline action form / governed write-back + #16 markings w/ propagation visibility |
| RFP-S30-012 | Degraded/denied/offline states shall fail closed: no merge, no activation, no erasure without policy verdicts | VOY-30-012 | AC-30-012 | 30 · region C · degraded banner (O-44) | register §1.1 fail-closed-default row (CR3 · CR5) · RFP-NF-001 |
| RFP-S30-013 | Audience criteria may include predictive scores (churn/propensity) computed via 26/08; every score renders its model/version + freshness and is a criterion, never a decision | VOY-30-013 | AC-30-013 | 30 · region F · score criterion row (`score churn v3 · actualizado 6 h`) | register §3 must-match row (CR7 delta 2: "scores via 26/08 as audience criteria") |
| RFP-S30-014 | Identity resolution shall render identity-provenance UX: per-identifier provenance, link provenance (evidence behind each link) and a consolidation KPI | VOY-30-014 | AC-30-014 | 30 · region E + K · provenance rows + `perfiles consolidados 68%` KPI | register §3 must-match row (CR7 delta 5: per-identifier, link provenance, consolidation KPI) |
| RFP-S30-015 | Documents cited as evidence (identity, DSR) shall render as doc id + its receipt only (O-40 owner = 25) — this screen never parses, extracts or treats document PII | VOY-30-015 | AC-30-015 | 30 · region K · evidence rows (doc id + receipt) | adjudication O-40 (one parser, one PII treatment in the product) |

## §3 HITL gates

Human-only verbs and the G-rows touching this screen (G-09 DSR reply send; AC-AG-003 global law):

| Gate | Human-only verb (solo humano) | REJECT-SELF site (×2) | Queue type (14) | Ruling source |
|---|---|---|---|---|
| Merge approval | `Aprobar merge` (region E) | UI: hidden for the requester-agent · service: refused fail-closed + denial receipt | **`identity_merge`** (`spec-only · gap` per adjudication §5; interim `action_execution` + visible `tipo pendiente` chip — never silently mis-typed) | VOY-30-002 · adjudication §5 enum extension |
| Erasure execution | `Ejecutar borrado` (region I) — human-only; propagates with a receipt **per destination** | agent prepares/tracks the clock only; never executes | DSR **reply send** = 09-04 → 14 as `data_export`-class (G-09, reply package contains data); erasure execution itself is the human gate + per-destination receipts | VOY-30-008 · G-09 |
| Activation enable | `Activar` (region F) / `Conectar` (region G) | agent-issued enable = denial receipt | `grant_change`-class where a grant is written (`spec-only · gap`; interim chip) | VOY-30-005 · AC-AG-003 |
| Consent change | `Editar consentimiento` (region D) | agent never changes consent | none — direct human write + propagation receipts | VOY-30-011 |
| API keys | `Crear clave` / `Revocar` (region H) | agent never sees or issues keys | none — direct human action + receipts | VOY-30-006 |
| Unmerge | `Unmerge` (region E) | human decision; undo = NEW receipt | none | VOY-30-003 |

`Rechazar` (merge candidate) records a reason + `merge_rejected` receipt. Nothing auto-approves;
timeouts return `expired` receipts (annex §6).

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01).** Agent lane: merge candidates with evidence diffs, segment/campaign
drafts, per-cell consent scans, DSR preparation, freshness-flag proposals — never approves, never
activates, never changes consent, never executes erasure, never touches keys. Human lane: the same
artifacts plus the human-only power set (approve/unmerge, activate/connect, consent, erasure, keys).
Both lanes write the same receipt shape (actor, lane, before/after, consent/sovereignty verdicts,
undo handle) into ledger 15. Zero model-brand strings (VOY-UIUX-D-02).

**Gap markers that MUST render verbatim** (RFP-00 §1.7; cleared only by the RFP-04 honesty audit):

| Marker (verbatim) | Where it renders | Truth basis |
|---|---|---|
| `spec-only · gap` (whole `/v1/cdp` plane: identity resolution, audience engine, activation, DSR execution, CDP serving layer) | every module region + inspector | annex §9: **no CDP backend** — designed, not built; register class **MISSING** (CustomerLake) |
| `< 50 ms [unverified]` on the Profile API latency goal | region H / §5 SLO row | RFP-NF-011 · exceeds §3 must-match (CR7 delta 3) — pinned and tested before it leaves `[unverified]` |
| `[inferred]` on DSR clock defaults — **LOPDP 15 d / GDPR 30 d** (design constants pending legal pinning in 09) | region I countdowns (`queda 12 d de 30`) | annex §9/§10 — the countdown UI names the statute and never pauses |
| `[inferred]` on fuzzy match scores (`tel 0.92`, `dirección fuzzy 0.81`) | region E evidence diffs | annex §10 — probabilistic; never presented as certainty |
| `[unverified]` on counts (`4.8 M perfiles`, `97.2% match`, audience sizes) | region C KPIs | annex §10 — illustrative mockup data |
| `spec-only · gap` on consent-propagation + erasure receipts until destination connectors exist | region D/I receipts | annex §9 gap register |

`[unverified]`/`[inferred]` are never the sole basis of a §2 row.

## §5 Screen-specific non-functional rows

| RFP ID | Non-functional obligation (shall) | Binding | Verification / evidence |
|---|---|---|---|
| RFP-S30-016 | The Real-Time Profile API latency goal SHALL stay pinned as `< 50 ms [unverified]` until measured; audience recompute cadence and sync watermarks SHALL be pinned and tested before they leave `[unverified]` | RFP-NF-011 · VOY-30-006 | exceeds §3 must-match row (CR7 delta 3) · honesty law RFP-00 §1.7 |
| RFP-S30-017 | DSR clocks SHALL run on LOPDP 15 d / GDPR 30 d `[inferred]` constants, name the statute in the countdown, never pause — including offline — and deep-link 09 | VOY-30-007 / AC-30-007 | annex §9 gap register · exceeds §1.1 statutory-DSR row (CR7) |
| RFP-S30-018 | Cell-level sovereignty SHALL be enforced on reads and exports — masked cells show `blocked`, never empty lies — and all routes SHALL be tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403) | RFP-NF-008 · annex §7 tenant rule | 13/09 specs · exceeds §1.1 sovereignty row |
| RFP-S30-019 | Degraded behavior SHALL fail closed: merges, activation and erasure denied without policy verdicts while clocks keep running server-side and re-render on reconnect | VOY-30-012 / AC-30-012 · RFP-NF-001 | annex §6 state matrix · CR3/CR5 fail-closed evidence |

## §6 Out of scope / owned elsewhere (O-row deep links — never a second state machine)

- **O-40** — document parse/extraction/gold labels/PII treatment = **25**; 30 cites doc id + receipt
  only (VOY-30-015).
- **O-31** — governed outbound export (masking + expiry + usage audit) = **21**; activation and
  erasure propagation write through that contract — 30 ships no export pipeline of its own.
- **14 (O-11)** — the sole approval queue: `identity_merge`-class items live there; 30 renders
  `PENDING` chips + deep links, never a second decision surface.
- **09** — sovereignty/DSR case, policy store, N-02 invariant (`unknown ≠ 0`, cited never restated);
  `Ver 09` deep links the case + lineage.
- **26 / 08** — predictive-score computation and its eval gates: 30 consumes scores as criteria with
  model/version + freshness (VOY-30-013) and never evaluates or deploys a model here.
- **G-09** — DSR reply send is owned by **09-04** and routes through 14 as `data_export`-class; 30
  tracks the request and the clock but never sends the reply package.

## §7 Traceability completeness

Programmatic count of distinct `VOY-30-*` IDs in the annex (2026-12-16): **15** —
`VOY-30-001 … VOY-30-015` (each with its `AC-30-*` twin, 15 of 15).

**All 15 covered** (RFP-S30-001…015 bind VOY-30-001…015 one-to-one; zero uncovered). §5 NF rows bind
to VOY-*/AC-* or RFP-NF-* IDs (RFP-NF-011 carries the Profile API SLO pin); no §2 row lacks a
VOY-* binding.
