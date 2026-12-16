# CR4 · Web Data / Scraping Suite — Competitive Screen Study

**Scope:** Voyant screens `06` · `06a`–`06f` (Web Data suite) vs **Octoparse** (primary), Databricks, Palantir — both human and agent lanes.
**Deliverable:** this doc (research only — no product code touched).
**Date:** 2026-12-16. All vendor facts from live fetches that day; anything unconfirmed is marked `[unverified]`.

## 0 · Method & sources

- **Octoparse (primary):** octoparse.com homepage; docs.octoparse.com `llms.txt` map; `docs.octoparse.com/en/ai-assistant/cloud-agent.md` + `how-it-works.md`; `en/platform/cloud-extraction.md`; `en/cloud/cloud-schedules.md`; `helpcenter.octoparse.com` articles *What is a custom task* (6470912), *Schedule tasks to run* (6470962), *What is Cloud Extraction* (6470910).
- **Databricks:** docs.databricks.com — ingestion index, Lakeflow Connect overview, Databricks Apps index (fetched 2026-12-16).
- **Palantir:** palantir.com/docs — Data Connection overview, Data connectivity & integration sidebar incl. full Available-connectors catalog (200+ entries), Pipeline Builder branches/schedules; websearch confirmations on AIP Logic / Agent SDK.
- **Screenshots:** 5 UI PNGs downloaded to `/private/var/folders/.../opencode/cr4_01..05.png` (Octoparse Help Center, intercom CDN) and **actually viewed** — described in-place below. Intercom URLs are signed and expire; the stable article URLs are cited instead.
- **Voyant ground truth:** `docs/design/screens/06-scraper.md`, `06a`–`06f` specs of record (VOY-* IDs, DUAL-DRIVE tables, gap registers).

## 1 · Market reality — read first (corrects the brief's assumption)

The brief assumed "the 06c web agent has no Octoparse equivalent." **That is no longer true.** Octoparse repositioned in 2026 as "The web data platform for humans and agents" and ships its own agent lane:

- **AI Assistant** (launched Oct 2026): chat intake "Paste a URL, or describe the data you need" with route picking — Templates-first / Browser Use / Cloud Agent (Beta) / Auto-detect.
- **Cloud Agent** (Beta): builds **and tests** a scraper autonomously before handover, with an "Agent's computer" panel (Agent to-dos + Live view). On Standard+ plans **"the scraper starts its first run automatically once it's built"** — i.e. **no HITL approval gate**. Limits: cloud-only, no signed-in sites.
- Full machine surface: MCP server (`search_templates`, `execute_task`, `export_data`, `search_tasks`, `start_or_stop_task`, `redeem_coupon_code`), API v2 (Cloud Agent endpoints w/ SSE stream events, Cloud Runs/Subtasks/Logs/Snapshots, schedule get/set/enable/disable/delete), API v1 + AgentTools API, CLI, Data Hub API (manifest validate → workspace draft → builds → releases → yank/unyank; secrets exposed as names + masks only).

**Strategic consequence:** Voyant's agent-lane advantage is *not* "we have an agent and they don't." It is **governance of the agent**: approval gates before unattended action (J4), REJECT-SELF (AC-AG-003), receipts for every decision, credential human-only, and honest gap labels where Octoparse markets (stealth, CAPTCHA, scheduling). Databricks and Palantir remain true honest gaps on agent-authored **web extraction** — neither found a surface where an agent authors a scraper (details in 06c).

---

## 2 · Screens

### 06 · Scraper Console (Template Browser · Job Monitor · Visual Builder)

| Row | Octoparse (human lane) | Octoparse (agent lane) | Databricks/Palantir nearest surface | Voyant lane |
|---|---|---|---|---|
| core surface | Desktop Custom Task console: built-in browser + workflow tree + data preview grid + Run (cr4_01/02) | AI Assistant chat home + "Agent's computer" panel; cloud task list | Databricks: no console equivalent — ingestion split across Lakeflow Connect UI + Add-data UI. Palantir: Data Connection overview (sources/syncs/exports) | One console: template browser · job monitor + step audit · builder · results · schedules/exports · proxies (`VOY-UIUX-F-06-01..06`) |
| key controls | Run/Save; workflow nodes Go to Web Page · Extract Data · Click to... · Pagination; Tips panel; Auto-detect web page data | Chat input + quick-start chips (prices · leads · SERP · docs); route picker | Connector config forms (Databricks); source/sync setup wizards (Palantir) | Six surfaces, one data model; agent rail reads the same feeds as the human UI (`VOY-UIUX-D-01`) |
| automation/agent affordances | Workflow auto-generated from recorded actions; AI Field Fixer; checkpoint resume (Desktop 10.2) | Cloud Agent builds+tests scrapers; MCP tools; API v2 + CLI | Databricks: SDK/CLI/Automation Bundles. Palantir: external transforms; Data Connection "agents" = connectivity workers, not LLM agents | Steps are JSON an agent drafts via `voyant.scraper.*`; pick-overlay selectors reusable by the agent (`VOY-UIUX-F-06-03`) |
| approval/HITL gates | None documented — "Check workflow" validates, it does not approve | **None**: Standard+ auto-starts the first run once built | Palantir: Pipeline Builder branch → propose → approve change; AIP Logic merges via approved proposal. Databricks: deploy gates `[unverified]` | Human-only publish + run approval (J4); agents never self-approve (AC-AG-003 REJECT-SELF) (`VOY-UIUX-F-06-05`) |
| scheduling | Cloud schedules Minutes→Monthly, Schedule ON/OFF, Next Run, overlap-skip, queues/priorities, cluster groups, Standard+ gating | API v2 schedule get/set/enable/disable/delete — agents can arm schedules ungated | Lakeflow Jobs; Palantir pipeline schedules w/ typed triggers | Renders but self-labels `spec-only · gap: scheduler not implemented (storage-only)` — no affordance implies a firing cron |
| export/API | Task data export + auto-export; REST API v1 | API v2 (Runs/Subtasks/Logs/Snapshots, SSE); AgentTools API; Data Hub API | Unity Catalog tables (Databricks); datasets/exports (Palantir) | 63 verified `/v1/scrape/*` routes + receipts; results link lineage + receipts (`VOY-UIUX-F-06-04`, `-06F-05`) |

**Screenshot evidence:** viewed `cr4_01.png` — Octoparse Custom Task console (1921×1039, annotated in-source): left = built-in browser on a retail search results page with a "Click the page element you'd like to extract" Tips overlay offering *Auto-detect web page data* and *Check workflow*; right = workflow tree (Go to Web Page → Pagination → Loop Item → Extract Data → Click to...) with a step inspector below (Action, URL field, Load URLs in the loop, JSON, Timeout 20s, General/Options/Retry tabs); bottom = Data Preview grid ("Total 18 line(s) of data, preview the first 10") with typed columns Title · Title_URL · Image · Price · Name · Score and per-row action icons. Top bar: Save + Run. Source: helpcenter.octoparse.com/en/articles/6470912-what-is-a-custom-task (image `2.png`, intercom CDN).

**Voyant RFP delta:** MATCH — template browser (`VOY-UIUX-F-06-01`, clone/simplify of the Octoparse catalog), job monitor (`-06-02`, clone), builder (`-06-03`, clone+agentic), results (`-06-04`, simplify). **EXCEED** — `-06-05` unattended runs are approval-gated (J4) where Octoparse auto-starts; `-06-06` proxies/fingerprints are human-only admin (agents excluded by policy) with honest status per element; `-06-02` per-step audit is machine-readable and receipted. Honest gap to declare in the RFP: Octoparse scheduling/queue depth (cluster groups, overlap-skip, priorities) exceeds our storage-only scheduler today.

---

### 06a · Scraper Hub · Web Data Home

| Row | Octoparse (human lane) | Octoparse (agent lane) | Databricks/Palantir nearest surface | Voyant lane |
|---|---|---|---|---|
| core surface | Homepage/hero + in-app Home tab; onboarding by templates | AI Assistant intake is the hub: one chat field routes everything | Databricks: workspace home / Add data. Palantir: Getting started + Data Connection overview | Intent-first hub: intent bar, quick-starts, three pillars, KPI strip, recent jobs, INBOX, checklist (`VOY-UIUX-F-06A-01..06`) |
| key controls | Search box "Paste a URL, or describe the data you need"; quick-start chips; Template Bundles entry | Route picker (Templates-first / Browser Use / Cloud Agent / Auto-detect) | Connector catalog search (Databricks); source catalog (Palantir) | Intent preserved into 06b or 06c; use-case deep-links prefilled (`VOY-UIUX-F-06A-01/02`) |
| automation/agent affordances | n/a (human onboarding) | Agent lane is the default entry — same chat drives templates, browser use, or cloud builds | Databricks: none at home. Palantir: AIP Assist entry points `[unverified]` | Dual-drive: intent routes to template search **or** Web Agent intake with provenance chips (`VOY-UIUX-D-01`) |
| approval/HITL gates | None | None — chat intent flows straight into build/run | Palantir proposals pattern exists but not at home surface | INBOX **needs-you** vs **receipts & updates**; every agent draft is a needs-you item (`VOY-UIUX-F-06A-05`) |
| scheduling | Not on home; schedules live in cloud task list | Not on home | n/a | Checklist's schedule item self-reports the scheduler gap (`VOY-UIUX-F-06A-06`) |
| export/API | n/a | n/a | n/a | KPI strip computed only from verified feeds; failed feeds render `unavailable`, never fabricated (`VOY-UIUX-F-06A-04`) |

**Screenshot evidence:** `[unverified]` for the Octoparse home/AI Assistant intake — page text fetched live (octoparse.com: hero "The web data platform for humans and agents", chat input, quick-start chips, Template Bundles, Data Hub nav w/ "Data Apps 128 apps") but **no screenshot viewed**; Databricks/Palantir home surfaces not screenshotted.

**Voyant RFP delta:** MATCH — `VOY-UIUX-F-06A-01` intent bar clones the Octoparse intake (paste URL or describe); `-06A-02` quick-starts clone their use-case chips. **EXCEED** — `-06A-03` the three pillars render **honest capability status** (`spec-only · gap` labels, no actionable CTA for unwired capabilities: scheduler storage-only, stealth unwired, no CAPTCHA) where Octoparse markets "Stealth cloud browsers (proxies · fingerprints · CAPTCHA)"; `-06A-05` INBOX maps decisions vs evidence to the dual-drive law; `-06A-06` checklist is receipt-derived. The Octoparse route picker is the pattern to beat on *speed*; ours wins on *governed routing with provenance*.

---

### 06b · Template Gallery & Bundles

| Row | Octoparse (human lane) | Octoparse (agent lane) | Databricks/Palantir nearest surface | Voyant lane |
|---|---|---|---|---|
| core surface | Template gallery 690+ templates with search + categories; Template Bundles (Maps · Amazon · SERP · Social); Data Hub marketplace of Data Apps (128) | `search_templates` MCP tool + Templates-first route: agent picks and parameterizes a template instead of building | Databricks: Marketplace (datasets/apps, simplify). Palantir: Marketplace products + "Add sync/schedule to a Marketplace product" | Catalog-driven gallery: search, categories, EC Business Bundle (SRI facturas · banco central · superintendencia) (`VOY-UIUX-F-06B-01/02`) |
| key controls | Search "paste a URL or describe"; Use/Preview per template; template parameter form | Agent fills parameters and executes (`execute_task`) | Marketplace listing/install flows | One-click Use/Preview → mirrored run form w/ typed `TemplateParam` (`VOY-UIUX-F-06B-04`) |
| automation/agent affordances | Templates are prebuilt workflows the user runs | Full agent loop: search → parameterize → execute → export, ungated | Palantir: marketplace items can carry syncs/schedules | Agent-drafted templates enter the catalog **only via human review** w/ draft diff (`VOY-UIUX-F-06B-05`) |
| approval/HITL gates | None documented for template use | None — agent can run a template directly | Palantir proposal review for marketplace changes (analogue) | VALIDATED/INVALID badge per `GET /v1/scraper/templates/validate`; INVALID cannot run (`VOY-UIUX-F-06B-03`) |
| scheduling | Templates run ad hoc or on cloud schedules | Agent can arm schedule via API v2 | Palantir marketplace schedules | Same storage-only scheduler honesty as 06e |
| export/API | Standard exports | `search_templates`/`execute_task`/`export_data` MCP + API v2 | Databricks Marketplace downloads; Palantir product APIs | Catalog provenance stated on screen: code-shipped vs DB-seeded rows, stored-but-not-executed steps (`VOY-UIUX-F-06B-06`) |

**Screenshot evidence:** `[unverified]` — gallery/bundle pages confirmed by live text fetches (docs.octoparse.com template map "Templates 690+/600+", homepage Template Bundles, Data Hub "128 apps") but no gallery screenshot viewed.

**Voyant RFP delta:** MATCH — `VOY-UIUX-F-06B-01/02/04` clone gallery search, bundles (plus a real EC public-sector bundle Octoparse lacks), one-click Use. **EXCEED** — `-06B-03` validation badges **gate runs** (a failing template cannot run; badge computed, not curated); `-06B-05` agent-drafted templates require human approval (REJECT-SELF enforced) vs Octoparse Cloud Agent which installs and auto-runs what it builds; `-06B-06` on-screen catalog provenance honesty — no leading system states its own seed gap.

---

### 06c · Web Agent Workspace

| Row | Octoparse (human lane) | Octoparse (agent lane) | Databricks/Palantir nearest surface | Voyant lane |
|---|---|---|---|---|
| core surface | None (human builds in Custom Task UI) | **AI Assistant / Cloud Agent (Beta)**: NL → built+tested scraper; "Agent's computer" panel w/ Agent to-dos + Live view | Databricks: no agent-authored extraction found — Pipeline Builder "Use LLM node" transforms data in pipelines, it does not scrape the web. Palantir: AIP Logic/Agent SDK compose ontology tools; Data Connection "Agents" are firewall-traversal workers. **No web-extraction authoring surface found in either** | NL → numbered plan + typed workflow draft, provenance-labeled; CHECKS panel; decision bar (`VOY-UIUX-F-06C-01..07`) |
| key controls | n/a | Chat task statement; agent to-dos; live view; handover of built scraper | Palantir: AIP Logic function canvas (branch-aware) | Typed steps w/ selectors + execution-scope badges (executes today vs stored-only) (`VOY-UIUX-F-06C-02`) |
| automation/agent affordances | n/a | Full autonomous build+test; MCP/API control of tasks; auto-run | Databricks Agents/Genie `[unverified]` — none author web extractions. Palantir Agent SDK sessions reviewable by users | Two disclosed engines (LLM-planned vs deterministic) instead of one opaque "AI"; agent reuses human selectors via `voyant.scraper.*` |
| approval/HITL gates | n/a | **None** — first run auto-starts on Standard+; no approvals, no receipts of decisions | Palantir: approved-proposal merge (AIP Logic), branch approve (Pipeline Builder) — for pipelines, not scrapers | Decision bar Approve & run / Amend / Reject + **REJECT-SELF** (AC-AG-003); credential binding human-only, masked (`VOY-UIUX-F-06C-04/05`) |
| scheduling | n/a | Agent can self-schedule via API v2 | Palantir schedules w/ triggers | CHECKS panel shows the unattended-schedule approval rule **before** any decision (`VOY-UIUX-F-06C-03`) |
| export/API | n/a | `execute_task`/`export_data`/SSE run events | Palantir external functions; Databricks custom connector SDK (code, not agent) | Evidence panel: draft diff, matched templates, provenance, checks, decision+run receipts (`VOY-UIUX-F-06C-06`) |

**Screenshot evidence:** `[unverified]` — Cloud Agent "Agent's computer" panel confirmed in text docs (`docs.octoparse.com/en/ai-assistant/cloud-agent.md`) but no screenshot viewed.

**Voyant RFP delta:** This screen corrects the brief: Octoparse **does** have an agent lane (see §1). MATCH — `VOY-UIUX-F-06C-01/02` clone "NL chat or visual builder" (Octoparse §1 positioning) with typed, auditable output. **EXCEED** — `-06C-03` CHECKS panel (validation · robots.txt · cost · blast radius · unattended rule) shown **before** the decision (Octoparse shows to-dos after delegation; Databricks lineage "impact before change" is the analogue but only for pipelines); `-06C-04` REJECT-SELF enforced and affordance-hidden (Octoparse/Databricks have no self-approval ban); `-06C-05` credentials human-only and never echoed; `-06C-06` full provenance chain + receipts; `-06C-07` distinct recoverable failure states (judge/plan, validation, conflict, timeout) vs bare failure. Declared gap: Cloud Agent's autonomous *build+test* loop is ahead of our NL lane's two-engine split on raw autonomy; we answer with governance and disclosure, not with a hidden autopilot.

---

### 06d · Scraper Builder (the heart — vs Octoparse workflow designer)

| Row | Octoparse (human lane) | Octoparse (agent lane) | Databricks/Palantir nearest surface | Voyant lane |
|---|---|---|---|---|
| core surface | Custom Task designer: Built-in Browser + auto-generated Workflow tree + Tips panel + Data Preview (cr4_01/02/03) | Cloud Agent writes the same workflow implicitly (no visible designer in agent lane) | Databricks Pipeline Builder canvas (typed transforms, per-node preview) — data pipelines, not web; Palantir Pipeline Builder likewise | Live browser canvas over `ws/scraper/visual/` + pick overlay + typed step list + step inspector (`VOY-UIUX-F-06D-01..08`) |
| key controls | Click element → Tips actions: Select all similar elements · Text · Link · Text+Link · InnerHtml · OuterHtml · Click URL · Hover · Loop click; DOM breadcrumb; Undo action; Expand selection; HTML-tag refinement | Chat only | Typed transform palette; node config forms | Eleven typed actions w/ `Add`; pick element → selector recorded into step inspector ("pick elemento → selector") (`VOY-UIUX-F-06D-02/03`) |
| automation/agent affordances | Workflow auto-generated; AI Field Fixer; Smart Decision Engine (Desktop 10.2) | Agent builds workflows without human in the loop | Palantir "Create a schedule with AIP"; no web-step authoring | Agent drafts typed steps as JSON and reuses human-picked selectors; never edits silently (`VOY-UIUX-F-06D-08`) |
| approval/HITL gates | None — "Check workflow" is self-service validation | None; built scraper auto-runs | Palantir: propose change → approve change → protected branches (pipeline analogue); Databricks expectations fail builds | `Validate workflow` runs vs fixtures and **gates** `Run draft`; publish + run approval human-only (J4) (`VOY-UIUX-F-06D-06`) |
| scheduling | n/a at design time | n/a | n/a | Per-step `Test`/`Test step` writes nothing to production data (`VOY-UIUX-F-06D-04`) |
| export/API | Workflow stored in task file; open REST API runs it | API v2 / MCP execute the task | Palantir export-pipeline code; Databricks jobs | Export/Import JSON round-trips shipped step fields; clipboard-only limit disclosed on the receipt (`spec-only · gap`) (`VOY-UIUX-F-06D-07`) |

**Screenshot evidence:** all viewed from helpcenter.octoparse.com/en/articles/6470912-what-is-a-custom-task —
1. `cr4_01.png` (see 06 for full description) — designer layout: browser left, workflow tree + step inspector right (General/Options/Retry, Timeout 20s, JSON toggle), Data Preview grid below;
2. `cr4_02.png` — the workflow tree alone: play button → blue "Go to Webpage" node → container with Pagination → Loop Item → Extract Data → Click to... → stop button; drag-and-drop node structure;
3. `cr4_03.png` — the Tips action palette: "Link selected and 18 similar elements found" → *Select all similar elements*; **Extract data**: Text · Link · Text+Link · InnerHtml · OuterHtml; **Hover & clicks**: Click URL · Hover on the selected element · Loop click; DOM breadcrumb DIV › DIV › DIV › DIV › H4 › A; *Undo action* button.

**Voyant RFP delta:** MATCH — `VOY-UIUX-F-06D-01/02/03` clone the proven designer loop (browser canvas, pick → action, typed actions, undo) — verified directly in cr4_01/02/03. EXCEED where it matters: `-06D-04/05` per-step isolation test + Selector guard health (match ratio · stability · fallback, icon+text) that no visual builder publishes; `-06D-06` Validate → human-only publish/run gate (Octoparse validates but never gates); `-06D-08` agent proposes fixes, human merges — REJECT-SELF enforced twice; `-06D-07` honest export receipt. RFP line: *typed steps are data (JSON) an agent can draft — and only a human can approve.*

---

### 06e · Cloud Runs & Schedules

| Row | Octoparse (human lane) | Octoparse (agent lane) | Databricks/Palantir nearest surface | Voyant lane |
|---|---|---|---|---|
| core surface | Cloud Extraction: task list w/ cloud-vs-local Run buttons, Status, Next Run column; run logs, snapshots, error screenshots, task splitting (cr4_05) | Cloud Runs/Subtasks/Logs/Snapshots API + SSE stream events; Cloud Agent monitors its own run | Databricks: Lakeflow Jobs runs + pipeline monitors. Palantir: sync runs w/ aborted-txn semantics, health checks | Run monitor (RUNNING/OK/FAILED/CANCELLED/QUEUED) + per-step inline errors + live audit + Cancel (`VOY-UIUX-F-06E-01/02`) |
| key controls | Run (cloud) / Run (local); filters (Cloud Status Running/Completed/Stopped); search; Schedule dialog (cr4_04) | start/stop via MCP/API | Job retry/timeout config; Palantir health checks w/ severity escalation | Display states map 1:1 to machine states; never a bare "failed"; KPI strip runs/day · rows · avg duration · stealth pass (`VOY-UIUX-F-06E-03`) |
| automation/agent affordances | Auto-export to formats; overlap-skip; queues; priorities; cluster groups | Agent can schedule, run, stop, export programmatically — ungated | Palantir streaming syncs; Databricks incremental reads | Both lanes write the same receipts into screen 15; cancel/retry = new receipt, never silent revert (`VOY-UIUX-F-06E-07`) |
| approval/HITL gates | None — schedules run unattended by design | None — auto-start policy (see §1) | Palantir change proposals exist for pipelines, not run scheduling | Unattended agent-drafted runs/schedules stay `pending-approval` until a human decides (J4) (`VOY-UIUX-F-06E-06`) |
| scheduling | Schedule a Cloud Run dialog: Saved Schedules, Once/Recurring, Minutes→Monthly, multiple start times, "next run at … (UTC)", Schedule ON/OFF; per-plan concurrency | API v2 schedule get/set/enable/disable/delete | Lakeflow Jobs triggers; Palantir typed triggers (cron/event) | Schedules list renders cron_expr/timezone/next-run/toggles **labeled** `spec-only · gap: scheduler not implemented (storage-only)` (`VOY-UIUX-F-06E-04`) |
| export/API | Auto-export + manual export from run | Export data tool + API v2 run artifacts (logs/snapshots) | Unity Catalog tables; Palantir dataset exports | STEALTH POSTURE card human-only admin (proxies, fingerprints, CAPTCHA state) — agents never see or edit these assets (`VOY-UIUX-F-06E-05`) |

**Screenshot evidence:** viewed from helpcenter.octoparse.com/en/articles/6470962-schedule-tasks-to-run —
1. `cr4_04.png` — "Schedule a Cloud Run" dialog: Saved Schedules (select + Save/Delete), Scheduling options Once vs **Recurring**, Recurrence Minutes/Hourly/**Daily**/Weekly/Monthly, Start time 10:00 with "+ Add time", "The next run will start at 2025-04-16 10:00 AM(UTC)" + Show more, **Schedule OFF / Schedule ON** buttons;
2. `cr4_05.png` — Task List: All Tasks dropdown, Cloud Status filters (Running/Completed/Stopped), Filters(3), Search; columns Task Name / Status / Next Run; one task row with paired **cloud Run + desktop Run** buttons both "Ready", Next Run showing "04/16 10:00" (annotated), second row "Not Set".

**Voyant RFP delta:** MATCH — `VOY-UIUX-F-06E-01/02` clone cloud run monitoring + per-step visibility (Octoparse "auditable step-by-step workflow" + Palantir aborted-txn parity). **EXCEED** — `-06E-06` approval-gated unattended runs vs Octoparse auto-start; `-06E-07` forward-only receipts (EXCEED vs all three); `-06E-03/04` honest KPI/scheduler labels instead of implied capability; `-06E-05` stealth posture human-only (agents excluded by policy) with per-element honest status — no fabricated CAPTCHA solve-rate, and we state plainly we do no CAPTCHA solving by design; `-06E-08` fail-closed: policy-store down → runs **denied**, not optimistically rendered. Declared gap: Octoparse's scheduling depth (queues, priorities, cluster groups, concurrency tiers) is production-hardened; ours is a labeled placeholder — the RFP must promise the J4 gate ships with the scheduler, not after.

---

### 06f · Data Hub · Data Apps · MCP/API

| Row | Octoparse (human lane) | Octoparse (agent lane) | Databricks/Palantir nearest surface | Voyant lane |
|---|---|---|---|---|
| core surface | Data Hub: datasets + Data Apps marketplace (128 apps); publishing via Data Hub API (manifest → draft → builds → releases → yank/unyank) | Same Data Hub API callable by agents; MCP server exposes search/execute/export | Databricks Apps (build/deploy data+AI apps to workspace, move between workspaces, CI/CD, embed); Palantir: Marketplace products + Workshop app publishing via approved proposals | Marketplace of versioned Data Apps cards + Publish + MCP panel + REST panel + Exports (`VOY-UIUX-F-06F-01..08`) |
| key controls | App listing/install; dataset download; secrets shown as names + masks | `redeem_coupon_code`, export, task tools | Databricks: deploy, compute sizing, security scanning at deploy. Palantir: branch → propose → approve → publish | Install = **grant request**; Publish = agent-draft → human publish; MCP panel renders exactly `GET /mcp-gateway/tools/list` (`VOY-UIUX-F-06F-02/03/04`) |
| automation/agent affordances | Agents can publish/release via API (yank/unyank included) — no human gate documented | Full agent lifecycle: build → publish → release ungated | Palantir Agent SDK sessions embeddable "so users can review" (review affordance, not a gate); Databricks Apps are code-deployed | MCP tenant-bound principal; unpermitted tools invisible; agent model shown as governed config id only (`VOY-UIUX-D-02`, no model branding) |
| approval/HITL gates | Not documented; install = download/import | None | Palantir approved-proposal merge for branch-aware apps (analogue); Databricks code security scanning findings triaged by humans | Install grant requires human approval; revoke/uninstall typed-confirmed + receipted; agents never self-approve (AC-AG-003) (`VOY-UIUX-F-06F-02`) |
| scheduling | Data Hub auto-delivery/exports [unverified in detail] | Same via API | Palantir marketplace schedules | Scheduled/auto delivery labeled `spec-only · gap` — **no export executor exists** (`VOY-UIUX-F-06F-06`) |
| export/API | Data Hub API + REST API v1/v2 | MCP tools + AgentTools API | Databricks Apps embed/CI-CD; Palantir product APIs | REST panel shows real `/v1/scrape/*` calls, Bearer + X-Tenant-ID, **token names only**; scraped data carries lineage edges + receipts (`VOY-UIUX-F-06F-05/07`) |

**Screenshot evidence:** `[unverified]` — Data Hub / Data Apps surfaces confirmed by live text (octoparse.com "Data Hub · Data Apps 128 apps"; docs Data Hub API publishing flow) but no screenshot viewed; Databricks Apps and Palantir publishing pages fetched as text only.

**Voyant RFP delta:** MATCH — `VOY-UIUX-F-06F-01/03` clone versioned app cards + publish flow (Octoparse manifest→draft→builds→releases is the deepest model here — cite it); `-06F-06` clone export formats honestly. **EXCEED** — `-06F-02` install-as-grant-request ("Octoparse installs are downloads"; Palantir's request-access + Approvals inbox is the only analogue); `-06F-04` MCP panel with tenant-bound principal and unpermitted tools invisible vs Octoparse's flat MCP tool list (which even includes `redeem_coupon_code` with no grant gating documented); `-06F-05` REST surface truth (63 verified routes, fail-closed 403 semantics); `-06F-07` lineage + receipts on scraped data like any ingestion; `-06F-08` grant-pending / app-degraded / export-failed / denied-403 states, no optimistic rows. Declared gap: the marketplace itself is `spec-only · gap` (design target) — the RFP must say so.

---

## 3 · Match vs exceed — summary

| Screen | MATCH (parity to claim) | EXCEED (RFP win) | Declared gap / honesty line |
|---|---|---|---|
| 06 Console | Template browser · job monitor · builder · results (clone) | Approval-gated unattended runs; human-only stealth admin; machine-readable per-step audit + receipts | Octoparse queue/cluster scheduling depth > our storage-only scheduler |
| 06a Hub | Intent bar "paste URL or describe"; quick-start chips | Honest capability status; INBOX needs-you vs receipts; receipt-derived checklist | Octoparse route picker is faster to first datum |
| 06b Templates | Gallery search · bundles · one-click Use | VALIDATED/INVALID run gate; human review of agent-drafted templates; on-screen provenance | Octoparse catalog 690+ templates > our seeded catalog |
| 06c Web Agent | NL → auditable workflow (clone+agentic) | CHECKS before decision (blast radius, cost, robots.txt); REJECT-SELF; credentials human-only; receipts | Cloud Agent autonomous build+test loop is ahead on raw autonomy |
| 06d Builder | Canvas + pick → typed action + undo (verified in cr4_01/02/03) | Selector guard health; Validate gates Run; human-only publish; agent-fix → human-merge | — |
| 06e Cloud | Run monitor + schedule dialog parity (cr4_04/05) | Approval-gated schedules; forward-only receipts; fail-closed denial; stealth honesty | Scheduler storage-only (`spec-only · gap`) — must ship with J4 gate |
| 06f Data Hub | Versioned cards · publish flow · export formats | Install = grant request; tenant-bound MCP w/ tool grants; REST truth; lineage + receipts | Marketplace is a design target (`spec-only · gap`); no export executor |

**Cross-cutting exceeds (all screens):** REJECT-SELF (AC-AG-003) — *no competitor bans self-approval*; receipts-on-every-decision — *no competitor ships an audit-of-decisions*; credential human-only; honest gap labels where competitors market (stealth, CAPTCHA, scheduling); `VOY-UIUX-D-02` governed model config (no model branding in UI).

**Cross-cutting honest gaps (state plainly in the RFP):** Octoparse 2026 has real agent lanes (Cloud Agent Beta) with autonomous build+test and deep cloud scheduling; our scheduler is storage-only, our stealth stack is built-but-unwired, our marketplace is spec-only, and we do no CAPTCHA solving by design. Databricks and Palantir have **no** web-scraping authoring surface at all (nearest: Lakeflow Connect ingestion, Data Connection generic/REST connectors) — that remains a true Voyant-vs-enterprise gap in our favor.
