# VOYANT-DESIGN-07 — Content, i18n & Privacy UX Standard

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · WCAG 2.2 AA
**Status:** Normative for every string, number and privacy microcopy rendered by the Voyant
console (26 live routes + `spec-only` screens). Extends — never redefines — the privacy registry
`VOY-UIUX-P-01…P-06` in `02-UIUX-SPEC.md` §7 with **content-level** requirements
`VOY-UIUX-P-C<nn>` (§6). Visual constants are referenced by token name only from
`docs/design/tokens/voyant-tokens.json`; this doc contains no color values and no raw hex.
Registry IDs here are append-only (02 §11).

---

## 1. Scope & governing thesis

| Source | What this doc takes |
|---|---|
| `02-UIUX-SPEC.md` §7 (P-01…P-06), §4 U-03/U-04/U-07, §5 N-11 | privacy + trust requirements to extend at content level |
| `screens/09` §4 (Sovereignty Console) + §5 (Provenance — "cita fuentes reales") | evidence vocabulary, badge language |
| `screens/15` (receipts/undo), `screens/14` (approvals), `screens/00` §5 (state matrix), `screens/02` §6 (secret warnings) | error/conflict/secret microcopy behavior |
| `tokens/voyant-tokens.json` `typography.*` | registers: `typography.family.editorial` (voice), `typography.family.mono` (evidence), `typography.size.micro` + `typography.letterSpacing.micro` (micro-labels) |

**Thesis:** the operator is a principal delegating to agents; copy exists to make agent work
**seeable, citable, grantable, correctable and revocable** (02 §1). Every string either (a) states
evidence, (b) explains a decision, or (c) enables the next action. Anything else is deleted.

## 2. Voice & tone

### 2.1 Registers (three, never mixed inside one element)

| Register | Typography binding | Used for |
|---|---|---|
| **Editorial voice** | `typography.family.editorial` **italic only** | empty-state lines, provenance quotes, annotations (never for errors or buttons — `01-COLOR.md` §6) |
| **Evidence voice** | `typography.family.mono` | ids, query text, policy reasons, timestamps, request ids — **verbatim, never styled into prose** |
| **Operator voice** | `typography.family.body` | labels, buttons, help, errors, confirmations |

### 2.2 Evidence-first — "cita fuentes reales"
- **No number without provenance.** Every figure carries a source badge resolving to source record + query + derivation chain (`screens/09` F-09-05); unbacked output is explicitly labelled `unsourced` — never presented as fact (AC-11-012).
- Claims use past-tense-of-computation verbs: "the run *produced*", "the query *returned*", "policy *decided* ALLOW" — never "we believe".
- Citations are clickable text, not footnotes: badge → raw source (`Copy citation` returns record id, query hash, timestamp).
- Uncertainty is labelled, never smoothed: `◔ partial`, `◔ stale`, `◆ unknown`, `▲ incomplete chain` carry their reason in text (IC-05, `05-MOTION-INTERACTION.md` §5).

### 2.3 Agent-transparency vocabulary (receipts language)
- **Vocabulary lock** (see §8 glossary): *agent · principal · charter · grant · approval · policy decision · operation · receipt · undo handle · lineage · verdict · tool · session · freeze*.
- **Never anthropomorphize beyond the agent model.** Permitted: "the agent proposed / ran / was denied / cited". Forbidden: "the AI thinks, wants, believes, feels, decided to help", "smart assistant", "magic". The agent **proposes and executes under grants; the human decides** (`09-AGENTIC-ADMIN.md` §0 thesis).
- Every agent-authored content block is marked as such (actor badge) with its policy decision available (U-07: 100% of agent actions show policy decision + receipt affordance).
- **Receipt language is literal:** "receipt", "inverse receipt", "undo handle", "policy trace". Undo copy always says what is written: "undone — inverse receipt written" (undo never "erases" history, `screens/15` §0).
- Denial and failure copy names the **mechanism** (missing grant, tenant binding, policy-store outage) — transparency over friendliness.

### 2.4 Tone rules
1. Authoritative and calm; no cheerleading ("Great job!"), no fear ("Danger!!").
2. Second person for actions ("you" in confirmations addressing the operator), zero person for system facts ("the run failed at step 3").
3. Blame-free errors: state what happened to *the system/data*, never what the user "did wrong".
4. Sentence case everywhere except micro-labels (SR-06). No exclamation marks in error/privacy copy.
5. Brevity budget: buttons ≤ 4 words; micro-labels ≤ 24 chars (SR-06); empty-state editorial line 5–14 words + one action (§7).

## 3. String rules (SR-01…SR-14)

| ID | Rule (shall) |
|---|---|
| **SR-01** | **Locale set:** `es-EC` is the default locale; `en` is full parity; **Kichwa is structure + glossary only — NOT a full translation** (§8.3). Locale lives in the shell governance strip (`system.locale`, `screens/12`) and is user-switchable (`screens/00` EN ▾ / ES-EC). Every string ships in ES-EC and EN; a missing EN string is a build defect, a missing Kichwa term is a documented gap, not a defect. |
| **SR-02** | **ICU MessageFormat only.** All translatable strings are ICU messages with **named** placeholders (`{count}`, `{actor}`) — no concatenation, no template-literal assembly of user-facing text, no string replacement of fragments (word order differs per locale). |
| **SR-03** | **Pluralization** uses ICU plural categories: `es-EC`/`en` → `one`/`other`; Kichwa plural handling is unspecified until community review (glossary status). Every counted string carries both forms ("1 receipt" / "{count} receipts"; "1 recibo" / "{count} recibos"). Zero is `other`, and copy must not assume zero means none (IC-05 unknown ≠ zero). |
| **SR-04** | **Select/format inside ICU:** status and role names use ICU `select`; numbers/dates inside strings use ICU number/date skeletons bound to `es-EC`/`en` (SR-10), never hand-formatting. |
| **SR-05** | **Long text & truncation:** labels wrap to 2 lines then ellipsize with full value in `title` + `aria-label` (WCAG 1.4.10, 3.1.2). **Design for German-length compounds and long surnames** ("Rechtsschutzversicherung", "Fernández de la Cruz Mamallacta"): buttons/labels must survive ≥ 1.5× ES-EC length and multi-part Hispanic surnames without clipping; ids/URNs use middle-truncation + copy button with full value on focus (`screens/02` §5, `screens/00` §5). Never clip with `overflow: hidden` and no recovery affordance. |
| **SR-06** | **Micro-labels** (the uppercase signature): `typography.size.micro` + `typography.letterSpacing.micro` + `typography.weight.black`; **ALL CAPS with word-level truncation forbidden** — if a label cannot fit `layout.card-min-width` at 24 chars, use the short glossary form or sentence case instead. Never uppercase strings that embed user data or localized names. |
| **SR-07** | **Sentence case** for buttons, headings, menu items ("Freeze all agents"); **verb-first imperatives** for actions; **noun phrases** for destinations; consistent verb pairing (`Save`/`Discard`, `Approve`/`Reject`, `Start erasure`/`Cancel request`). |
| **SR-08** | **Verbatim evidence strings are never translated or reworded:** policy reason text, gateway denial text, Keycloak `detail`, SQL, error `detail` payloads render in `typography.family.mono` as received (evidence, `screens/14`/`screens/15` §6) — the *frame* around them is localized, the evidence itself is not. |
| **SR-09** | **Language of parts** (WCAG 3.1.2): mixed-language content carries `lang` attributes (`lang="es-EC"` for ES-EC agent answers inside an EN shell — `screens/00` §6.3); quoted evidence strings keep their original `lang`. |
| **SR-10** | **Number/date/currency formatting is delegated** to `Intl.*` with explicit locale (§4) — `toLocaleString()` without an explicit `es-EC`/`en` locale is a defect (shipped views call it bare). |
| **SR-11** | **No gendered or role-assuming language** about people: use role nouns ("la persona titular", "el/la operador(a)" avoided → "quien opera", "the operator", "the data subject"); Spanish copy uses neutral constructions where possible and the glossary's fixed forms otherwise. |
| **SR-12** | **Terminology lock:** glossary terms (§8) are the only allowed names for platform concepts; synonyms in one screen ("ticket" vs "request" vs "case") are defects. Shipped EN labels (`REQUEST_TYPE_LABELS`, `screens/14`) are the EN side of the lock. |
| **SR-13** | **String length budget by slot:** buttons ≤ 4 words · chips/badges ≤ 24 chars · empty-state line 5–14 words · error reason ≤ 3 lines + expander · help text ≤ 2 lines at `layout.card-min-width` (`screens/13` clamp pattern). |
| **SR-14** | **Keyboard-hint notation** is locale-independent: chords render as `⌘K`, `Ctrl/⌘+Enter`, `Esc` in `typography.family.mono`; hint text is translatable, glyphs are not. |

## 4. Numbers, dates & currency (Ecuador)

| Concern | Rule |
|---|---|
| **Locale** | `es-EC` default; `en` second. Formatting always via `Intl.NumberFormat(locale, …)` / `Intl.DateTimeFormat(locale, …)` / `Intl.NumberFormat(locale, {style:'currency', currency:'USD'})` — separator glyphs come from the locale data, never hand-built strings (SR-10). |
| **Currency** | **USD** is the platform currency (Ecuador is dollarized). Render with the locale currency pattern; show the ISO code `USD` in multi-currency or export contexts and in tooltips; never imply another unit. Amounts in mono for tables; cost telemetry (`cost Σ`, `screens/03`) follows the same rule. |
| **Dates** | Short form in tables/chips (`typography.size.caption`); long form in prose ("15 de diciembre de 2026"). **Timestamps always carry their zone** — audit/receipt times are UTC-rendered with explicit `Z`/offset in `typography.family.mono`; business-local times use `America/Guayaquil` and say so. Relative ages ("hace 2 h") are allowed only with the absolute value in `title`/tooltip. |
| **Statutory clocks** (ARCO/DSR SLAs, retention) | absolute deadline date is primary ("vence 15 ene 2027"), relative remaining secondary — a legal clock is never only "in 30 days". |
| **Percent / ratios** | locale percent pattern; eval scores keep fixed precision in mono so columns align; never mix fraction and percent in one column. |
| **Ids** | always `typography.family.mono`, middle-truncated + copy; ids are never localized, re-cased or prettified. |

**Table alignment rules:** text left-aligned; numbers, currency and percentages **right-aligned** in
`typography.family.mono` (tabular alignment for scanability); ids mono left; status badges centered
with glyph + text (never color alone, WCAG 1.4.1); dates sort by real value (ISO 8601 in the data
layer — `voyant-pivot-table` sorts numerically, never by formatted string); a totals row uses
`typography.weight.bold` and keeps the column's alignment.

## 5. Error message grammar

**Every error/denial message has exactly three parts + identity:**

1. **What happened** — one factual sentence, present tense, blame-free ("This request was denied.").
2. **Why** — the mechanism verbatim where the system knows it: missing permission, tenant binding, policy decision, outage ("role `voyant-analyst` lacks `write:governance`"; "JWT ↔ X-Tenant-ID mismatch").
3. **What to do next** — one concrete action or an honest "there is no action for you here" ("Ask a tenant admin for the grant", "Retry after the policy store recovers", `Request access`).
4. **Identity:** request id (mono, copyable) and a `View policy trace` deep link where a policy decision is involved (U-03 recoverability, A-08).

**Grammar rules:**
- **"DELETED" is not an error.** Successful deletion/erasure renders as a **neutral/success state** with its receipts note ("receipts retained") — never `theme.*.danger`, never error styling, never the word "error" (receipts law, `screens/15` AC-15-002). The danger styling is reserved for *failed* destructive operations.
- **Denial messages name the missing permission** — transparency is a security feature here ("DENIED — no grant `execute:tool:voyant.ingest`", gateway deny → policy trace line in the rail, `screens/00` §8). Never a bare "Forbidden", "Error", "Something went wrong", or an empty panel.
- Destructive confirmations state the **consequence set** (cascade preview: what is affected) and the typed token required (IC-06 in `05-MOTION-INTERACTION.md`).
- Errors never reveal secrets or masked payloads (N-11); they may reveal *that* masking applies (§6 C-07).
- Optimistic-rollback errors (MI-05) additionally say the value was restored: "the change was not saved — your previous value is back".

## 6. Privacy & LOPDP content patterns (`VOY-UIUX-P-C<nn>`)

Content-level requirements extending `02-UIUX-SPEC.md` §7 (P-01…P-06) — same obligations, now with
required copy behavior. IDs append-only.

| ID | Extends | Requirement (shall) — content behavior |
|---|---|---|
| **VOY-UIUX-P-C01** | P-01 | **Consent copy states purpose, scope and version** in one place: what data, for what activity, lawful basis, consent version id (`typography.family.mono`), and the revocation control **on the same surface** (never a settings detour). Revocation confirmation says the effective scope: "revoked — takes effect on the next request (P-01: within 1 request)". |
| **VOY-UIUX-P-C02** | P-01 | **Consent history is readable prose**, not a log dump: each entry = date + version + who changed it + what changed; withdrawal is shown as a first-class event, never styled as a deletion. |
| **VOY-UIUX-P-C03** | P-02 | **ARCO/DSR request microcopy names the right in LOPDP terms** — acceso, rectificación, cancelación/eliminación, oposición, restricción, portabilidad, suspensión (`screens/09` §4 right picker) — with the statutory clock as absolute date (§4) and the ticket id in mono. The request form explains identity verification before submission. |
| **VOY-UIUX-P-C04** | P-02 | **ARCO ticket status vocabulary is closed**: `received · verifying identity · in verification · fulfilled · partially fulfilled · rejected (with stated reason) · withdrawn`. Rejection **must** state the reason + the appeal/authority path (LOPDP supervisory authority), never a bare "rejected". SLA breach copy states the delay and the new date. |
| **VOY-UIUX-P-C05** | P-03 | **Sovereignty Console actions are verb-labeled by right** ("Start erasure (Art.17)" not "Delete"); each action preview states affected datasets, cascade and retention exceptions *before* confirm; the workflow id + status are shown after ("workflow `{id}` — status, report and certificate available"). |
| **VOY-UIUX-P-C06** | P-04 | **Mask badges are labelled in words**, not only glyphs: `dato protegido` / `protected data` badge on every governed/masked field (AEGIS cell/column masks), with the masking policy id in `title`; badge text participates in SR-06 micro-label style but keeps sentence-case accessible name for screen readers. |
| **VOY-UIUX-P-C07** | P-04 | **Redaction honesty:** masked-value (`••••`, `dato protegido`) and no-access (`■ redacted — no access`) are **distinct** states with distinct copy; neither may ever be silently rendered as an empty string, blank cell or `0` (IC-05 unknown ≠ zero). The badge affordance offers `Request access` where a request path exists (`screens/03`). |
| **VOY-UIUX-P-C08** | P-06 | **Retention clocks are visible human copy** on the object/dataset: "retained until {date} (basis: {classification.retention_days} days)" plus the basis name; expired-retention states say what happens next ("eligible for deletion — scheduled") and never claim deletion that has not run. |
| **VOY-UIUX-P-C09** | P-06 | **Deletion/erasure confirmations** carry: cascade scope (what else is affected), the typed token (IC-06), the receipts-retained statement ("receipts retained — the audit ledger is append-only"), and, for GDPR erasure, the certificate promise ("a deletion report and certificate are generated"). Post-action copy is a neutral state, not an error (§5). |
| **VOY-UIUX-P-C10** | P-06 | **Deletion workflow status copy** maps the real workflow states of `/governance/gdpr/status` to prose with timestamps ("started 09:14Z · deleting · certificate ready") — no fabricated progress, no optimistic "deleted" before the workflow completes (N-02). |
| **VOY-UIUX-P-C11** | P-05 | **Sovereignty/residency badges name the region in words**: `datos en Ecuador` / `data residency: Ecuador`, `cross-border transfer: approved {ref}` / `transfer requested — not approved`; **a transfer is never auto-approved and never implied complete** — the approval reference or the pending state is always visible before any transfer UI completes (`screens/09` §4 Transfers). |
| **VOY-UIUX-P-C12** | P-04 · N-11 | **Secret/credential surfaces warn in the user's locale** with the fixed human-only rule: "Never share this screen with an agent session" (`screens/02` §6); reveal toggles are human-only and their help text says so; secrets never appear in error detail, agent context or copy-to-clipboard affordances. |

Privacy copy register: same three registers (§2.1); privacy microcopy is operator-voice, calm and
precise; legal article references are allowed in `title`/tooltip, never as the primary sentence.

## 7. Content for the 9 states

State set is normative (`09-AGENTIC-ADMIN.md` §8). Copy contract per state:

| State | Copy contract |
|---|---|
| **empty** | **Editorial line** in `typography.family.editorial` italic (5–14 words, one thought) **+ exactly one primary action** ("No saved explorations yet — save a search to make it repeatable."). Never muted-grey instruction text (`01-COLOR.md` §6). Optional second line explains the sourcing/trust contract where relevant (`screens/09` §5.5). |
| **loading (skeleton)** | Short neutral status text for the live region ("Cargando… / Loading…") + `aria-busy`; no jokes, no "one moment please". |
| **denied (403/401)** | Full error grammar (§5): what/why/next + request id + tenant + `View policy trace`; hard card **in place of** data; names the missing permission or the tenant mismatch verbatim. |
| **degraded (policy-store down)** | Fixed banner text naming the mechanism and the posture: "Governance unavailable — actions are DENIED and audited." Writes disabled; reads marked "unverified"; no fabricated data (AC-AG-005). |
| **partial-data** | Per-panel pills `◔ stale`/`◔ partial` with age + `Refresh`; freshness note ("receipts up to {time}"); the copy distinguishes *stale* from *absent* (empty ≠ no activity). |
| **pending-approval** | Neutral waiting copy naming the gate ("waiting on you" / "awaiting approval — {request_type}"), age + expiry countdown with absolute expiry date (SR/statutory clocks), link to the inbox of record. Never "in progress" euphemisms for a human bottleneck. |
| **conflict** | Blocked-banner grammar from IC-04 (`05-MOTION-INTERACTION.md` §5): object, edit time, actor, colliding fields, later receipt ids, and the two exits (`Amend instead` / `Force with approval`) — never silent clobber. |
| **offline** | "Offline — showing last synced state at {time}"; writes are disabled or "queued for review — will not send silently"; undo disabled ("undo requires the ledger"). |
| **long-text / i18n** | SR-05/SR-06 govern: wrap 2 lines + tooltip + `title`/`aria-label` full value; ES-EC strings fit `layout.card-min-width`; policy reasons render verbatim with 3-line clamp + full text in the drawer (`screens/15` §6). |

## 8. Glossary & Kichwa scope

### 8.1 Vocabulary lock (ES-EC · EN) — extract; the owned registry lives with `03-COMPONENTS.md`

| Concept | ES-EC | EN | Note |
|---|---|---|---|
| actor that operates | agente | agent | never "asistente/IA" |
| human of record | persona titular / operador | principal / operator | role words stay exact (02 §1) |
| authorization to act | grant / concesión | grant | code word `grant` untranslated in mono contexts |
| human decision gate | aprobación | approval | |
| policy outcome | decisión de política | policy decision | rendered verbatim (SR-08) |
| immutable proof row | recibo | receipt | never "log entry" |
| inverse receipt action | deshacer (recibo inverso) | undo (inverse receipt) | "undo never erases history" |
| masked field | dato protegido | protected data | badge label (C-06) |
| no access | sin acceso — redactado | redacted — no access | distinct from masked (C-07) |
| data location | residencia de datos | data residency | badge wording (C-11) |

### 8.2 Message-catalog structure (all locales)
Keys are stable ICU ids grouped by surface (`shell.*`, `error.*`, `privacy.*`, `state.*`,
`receipts.*`); ES-EC is the source locale; EN is a required sibling; glossary terms are referenced,
not re-spelled, inside messages (SR-12).

### 8.3 Kichwa — honest scope (structure + glossary, **not** translation)
- Voyant commits to **grammatical-structure readiness and a controlled glossary only**. There is no
  shipped Kichwa translation and none may be claimed in-product.
- **Structure:** message keys support free word order (ICU named placeholders, SR-02), no
  gender/number inflection assumptions baked into placeholders (SR-11), and slot lengths sized for
  agglutinative forms (SR-05/SR-13 budgets).
- **Glossary:** a `kichwa` column in the catalog with per-term status `candidate · community-reviewed
  · rejected`; only `community-reviewed` terms may render in a Kichwa UI pass. Untranslated strings
  fall back to ES-EC with `lang="es-EC"` (SR-09) — silently mixing untranslated Kichwa into the UI is
  forbidden.
- Any future Kichwa pass is `spec-only` and requires community review evidence per term; the
  language switcher shows Kichwa as "glosario — interfaz en es-EC" until then (no false completeness).

## 9. Verification & traceability

| Contract | Verify |
|---|---|
| SR-01…SR-14 string rules | lint for ICU usage (no concatenated UI strings) + pseudo-locale expansion test (SR-05 German-length budget) |
| SR-10 / §4 formatting | unit tests assert `Intl` usage with explicit locale; bare `toLocaleString()` is a review defect |
| §5 error grammar | e2e: every error surface renders what/why/next + request id (A-08) |
| P-C01…P-C12 | privacy copy review + e2e on Sovereignty Console flows (`spec-only` surfaces → planned tests tagged per 02 §10) |
| §7 nine states | per-screen state-matrix review (each `screens/*` §state matrix row must match this copy contract) |
| Voice rules §2 | review checklist at UX-2/UX-5 gates; agent-transparency vocabulary enforced in rail copy |

| Item | Location |
|---|---|
| Privacy parent registry | `02-UIUX-SPEC.md` §7 (P-01…P-06) |
| Sovereignty Console / provenance screens | `screens/09-governance-lineage.md` §4, §5 |
| Receipts/undo & conflict copy | `screens/15-receipts-ledger.md` + `05-MOTION-INTERACTION.md` IC-04/IC-05 |
| State set (normative) | `09-AGENTIC-ADMIN.md` §8 |
| Token bindings (typography) | `docs/design/tokens/voyant-tokens.json` `typography.*` |
| Shipped locale/format layer | `dashboard/src/*` views call `toLocaleString()` bare — superseded by SR-10 (gap) |
