# VOYANT SYSTEM ARCHITECTURE & STACK (2026-12-16) — the full picture in diagrams

**Status:** `active · RFP-phase input` — architecture annex of the Voyant RFP.
**Compliance:** ISO/IEC/IEEE 42010:2011 · ISO/IEC/IEEE 29148:2018
**Parents:** `docs/design/12-ENGINEERING-STACK.md` (coding layer) · `11-STACK-STANDARD.md` (UI) ·
`docs/plans/2026-12-16-IMPLEMENTATION-PLAN.md` (build order) ·
`docs/design/research/competitive/vendor/kestra-adoption-study.md` (execution plane decision).
**Law:** features are copied, CODE is never copied. Open-source engines are adopted as
DEPENDENCIES with their license recorded (VOY-ENG-LAW-01/02).
**Agent package:** machine-readable map = `diagrams/architecture-map.json`; canonical diagram
sources = `diagrams/A…D.mmd` (mermaid). Agents extend diagrams from the map and keep node labels
free of `():"'§` (sequence message text is exempt).

---

## 1. The stack in one table

| Layer | What it is | Status |
|---|---|---|
| Surfaces | Web console · Desktop · Mobile (one Vue 3 + TS + Tauri 2 codebase) · CLI · typed SDK · MCP clients | design standard locked |
| Frontend | Vue 3 Composition API · Vite 7 · Pinia · Vue Router 4 · tokens SSOT · es/en i18n · WCAG 2.2 AA | `11-STACK-STANDARD` |
| API | Django 5 + Django Ninja (505 live routes) · Django Channels WS/SSE · GraphQL · MCP server at `/mcp` (80 tools) | live spine |
| Trust core | Approvals + REJECT-SELF service · Receipts ledger + inverse-receipt undo · AEGIS policy engine (fail-closed) · Lineage · Versioning · DSR clocks | live spine + RFP |
| Agent platform | Agent sessions · MCP Grant Studio · confirm-before-write · CRUCIBLE eval gates · YACHAQ dual-drive overlay · spend/rate/guardrail/anomaly plane | live spine + RFP |
| Data engines | Ingestion/CDC · SQL workbench · Ontology · Pipelines · Web Data suite 06 · Search | live spine + RFP |
| Verticals | 23 databases · 25 documents + 27 retrieval · 26 models · 28 app studio · 29 SecOps + 30 CDP · 31 clean rooms + 32 notebooks | RFP (spec-only · gap today) |
| Execution plane | **Kestra (Apache-2.0, ADOPTED dependency)** scheduler + triggers + DAG executor + workers · Temporal for durable business workflows · Kafka + Flink streaming | Kestra = ADOPT, adapter ours |
| Storage | Postgres (system) · DuckDB (local + desktop engine) · MinIO/S3 (objects) · Redis | live |
| Security infra | Vault (secrets — sole system of record) · OPA · OIDC/SCIM | live + RFP |
| Observability | OTEL · Prometheus · Grafana · Loki · Tempo · queryable system tables | live + RFP |

---

## 2. Diagram A — layered system architecture

```mermaid
flowchart TB
  subgraph SURFACES[Surfaces - one codebase]
    WEB[Web console Vue 3]
    DESK[Desktop Tauri 2]
    MOB[Mobile Tauri 2]
    CLI[CLI]
    SDKV[Typed SDK]
    AGCLI[Agent MCP clients]
  end
  subgraph FRONT[Frontend layer]
    SHELL[00 shell - palette - inbox - agent fab]
    SCR[Screens 00 to 32]
    UI[Design system - tokens SSOT]
    STORES[Pinia domain stores]
  end
  subgraph API[API layer]
    NINJA[Django Ninja - 505 routes]
    WS[Channels WS and SSE]
    MCPSRV[MCP server - 80 tools]
    GQL[GraphQL]
  end
  subgraph TRUST[Trust core - every write passes here]
    APPR[Approvals + REJECT-SELF service]
    RECE[Receipts ledger + inverse undo]
    AEGIS[AEGIS policy engine - fail closed]
    LIN[Lineage + provenance]
    VER[Versioning + snapshots]
    DSR[DSR clocks - LOPDP and GDPR]
  end
  subgraph AGENTS[Agent platform]
    SESS[Agent sessions + leases]
    GRANT[MCP Grant Studio]
    CONF[Confirm before write]
    CRUC[CRUCIBLE eval gates]
    YACH[YACHAQ dual-drive overlay]
    SPEND[Spend - rate - guardrails - anomaly feed]
  end
  subgraph DATA[Data engines]
    ING[Ingestion + CDC]
    SQLW[SQL workbench]
    ONT[Ontology]
    PIPE[Pipelines]
    SCRA[Web Data suite 06]
    SRCH[Search]
  end
  subgraph VERT[Verticals]
    V23[Databases - branches - PITR]
    V25[Documents + retrieval]
    V26[Models - registry + serving]
    V28[App studio]
    V29V[SecOps + CDP]
    V31V[Clean rooms + notebooks]
  end
  subgraph EXEC[Execution plane]
    KESTRA[Kestra scheduler + workers - Apache 2.0 adopted]
    TEMP[Temporal durable workflows]
    KAFKA[Kafka + Flink]
  end
  subgraph STORE[Storage]
    PG[Postgres]
    DUCK[DuckDB]
    OBJ[MinIO and S3]
    RED[Redis]
  end
  subgraph INFRA[Security and observability]
    VAULT[Vault - secrets system of record]
    OPA[OPA policy decisions]
    OTEL[OTEL - Prom - Grafana - Loki - Tempo]
  end
  SURFACES --> FRONT
  FRONT --> API
  API --> TRUST
  API --> AGENTS
  API --> DATA
  DATA --> VERT
  AGENTS --> TRUST
  VERT --> TRUST
  DATA --> EXEC
  AGENTS --> EXEC
  TRUST --> STORE
  DATA --> STORE
  EXEC --> STORE
  TRUST --> INFRA
  EXEC --> INFRA
```

## 3. Diagram B — the dual-drive HITL loop (the soul of every screen)

```mermaid
flowchart LR
  H[Human action] --> PROP[Proposal]
  A[Agent action] --> PROP
  PROP --> CHECKS[CHECKS panel - blast radius - cost - policy]
  CHECKS --> INBOX[Approvals inbox 14]
  INBOX --> DEC{Independent decider}
  DEC -->|approve| EXEC[Execute mutation]
  DEC -->|deny| DENY[Denial receipt]
  EXEC --> RECEIPT[Forward-only receipt]
  RECEIPT --> UNDO[Undo = inverse receipt]
  DENY --> LEDGER[Receipts ledger 15]
  RECEIPT --> LEDGER
  UNDO --> LEDGER
  SELF[Agent tries to approve own item] --> BLOCK[REJECT-SELF twice]
  BLOCK --> DENY
```

Laws enforced in this loop: REJECT-SELF twice (affordance hidden + service DENY fail-closed) ·
human-only typed-confirm gates on destructive verbs · undo is never a silent revert ·
nothing renders an optimistic default (`unavailable` is truth).

## 4. Diagram C — execution plane with adopted Kestra

```mermaid
flowchart LR
  S19[Screen 19 workflows] --> APIB[Voyant API - receipt bridge]
  S06E[Screen 06e cloud schedules] --> APIB
  S10[Screen 10 streaming] --> APIB
  APIB -->|create flows disabled| KAPI[Kestra REST API]
  TRIG[Trigger enable = approval item] --> KAPI
  KAPI --> KSCHED[Kestra scheduler - Apache 2.0]
  KSCHED --> KWORK[Kestra workers]
  KWORK --> RUNNERS[Task runners - process - docker]
  KWORK --> KAF[Kafka and Flink events]
  KAPI --> HIST[Execution history]
  HIST --> R19[Runs matrix - Gantt - attempt chips]
  KAF --> INBOX2[Dual-drive inbox - SLA labels]
  VAULT2[Vault - per-execution secrets] --> RUNNERS
  RECE2[Receipts per execution] --> LEDG[Receipts ledger]
  HIST --> RECE2
```

Adoption boundary (from the Kestra study, 10 ADOPT / 11 ADAPT / 4 BUILD):
- **ADOPT as-is:** scheduler + 6 trigger types · DAG execution + retries/backoff/timeout ·
  subflows · event triggers · KV store · Process/Docker runners · plugin catalog · namespaces.
- **ADAPT behind our layer:** YAML versioning behind human publish · execution history behind
  receipts · notifications → inbox · Approval task → REJECT-SELF · concurrency/quotas ·
  tenant↔namespace mapping.
- **BUILD ours (Kestra cannot):** receipts ledger · RBAC/SSO/grants · cost attribution ·
  worker-group pooling policy.
- **Never:** Kestra's UI is never embedded (its AI sidebar carries model branding — D-02);
  Kestra OSS secrets are never the system of record (no encryption/audit/ACL — Vault only).

## 5. Diagram D — build order (packages)

```mermaid
flowchart TB
  F[PKG-F foundation] --> G[PKG-G governance core]
  G --> D[PKG-D data ops]
  G --> A[PKG-A agent platform]
  G --> W[PKG-W web data suite]
  G --> O[PKG-O ops]
  G --> X[PKG-X admin and distribution]
  A --> V[PKG-V1 to V6 expansion verticals]
  W1[PKG-W1 Kestra adapter] --> O
  Dx[PKG-Dx data extensions] --> D
  Ax[PKG-Ax tune loop] --> A
```

Everything not connected sideways is parallelizable after PKG-G. Milestones M0–M7 with exit
criteria in `docs/plans/2026-12-16-IMPLEMENTATION-PLAN.md` and the features-in-code registry in
`docs/design/12-ENGINEERING-STACK.md` §3.

## 6. What we do NOT build (adopted or deliberately absent)

| Not built | Instead | Source |
|---|---|---|
| Cron/trigger/runner engine | Kestra Apache-2.0 dependency + our receipt bridge | Kestra study |
| Embedded OLTP engine | DuckDB for local/desktop + a governed database plane for 23 | MotherDuck/DuckDB study |
| CAPTCHA solving / stealth marketing | absent BY DESIGN, honestly labeled | CR4 |
| Model-brand surfaces | LLM configurable in System Settings (D-02) | platform law |
| Fake/placeholder code | no stubs, no TODOs — `spec-only · gap` markers only | RULES §5/§6 |

## 7. VOY-ARCH-LAW-00 — the no-fallback law (normative, whole project)

**Law.** No fakes. No bypasses. No fallbacks. Only real code. When something does not work it
FAILS — loudly, receipted, fail-closed. Every concern has exactly ONE production path; a second
path that lets work continue when the real path failed is a defect, not resilience. Stated at
project start; re-affirmed 2026-12-17 as architecture law.

### 7.1 Definitions (nothing honest is removed, nothing dishonest survives)

| Class | Verdict | Examples |
|---|---|---|
| Fallback — a second path masking the first one's failure | **FORBIDDEN · delete** | `or "default"` tenant · `default_tenant_id` helper · shared/system-tenant escape · dev-mode engine · reroute to another engine · silent `except: pass` · degraded mode |
| Bypass — skipping the law to make it work | **FORBIDDEN · delete** | schedule created enabled without the approval item · write without `X-Tenant-ID` · receipt-less mutation · seeded fabricated data |
| Fake — invented values presented as real | **FORBIDDEN · delete** | fabricated metrics/counts · mock data in production paths · placeholder code pretending to be an engine |
| Honest empty / fail-closed refusal | **REQUIRED · keep** | `spec-only · gap` · `—` / `unavailable` / `unknown ≠ 0` (SR-08) · 400/403 refusal with named reason · empty gallery (06b law) |
| Contractual retry — bounded, receipted, same path | **ALLOWED · keep** | `RetryPolicy` fixed bounds + receipts; never a silent engine or tenant switch |

One line: honest emptiness reports the truth; a fallback hides a failure.

### 7.2 Seam failure semantics (single path per seam)

| Seam | Failure | Behavior |
|---|---|---|
| Boot — DB/TLS/SECRET_KEY/secrets | missing or invalid | service refuses to boot; no defaults, no auto-generated keys |
| Tenant resolution | missing or invalid `X-Tenant-ID` | request refused with a named reason; no default or shared tenant |
| Kestra execution | engine unreachable or flow error | the job FAILS receipted; no reroute to any other engine — an outage is reported, never masked |
| Temporal activity | retries exhausted | terminal failure + receipt; no shadow re-execution |
| Kafka publish | broker unreachable | producer error surfaces; no silent DB staging |
| Approval gate (enable/deploy/train/release) | no human grant or self-decision | denial receipt (REJECT-SELF); nothing proceeds |
| Scraper target | selector or HTTP failure | failed run + receipt; no fabricated rows, no partial-success claims |

### 7.3 Engine map — one job per engine, zero overlap

| Engine | Owns | Never owns |
|---|---|---|
| Kafka (+Flink, CDC, MQTT) | event backbone — what happened; Kestra triggers consume its topics | orchestration · governance |
| Kestra (adopted Apache-2.0, improved by us) | ALL job execution — 05 pipelines · 19 flows · 10 streaming jobs · 20 dispatch · 22 scans · verticals' scheduled jobs · scrape-schedule firing | receipts · approvals · tenancy · secrets of record · screens |
| Temporal (live: 18 workflows / 63 activities) | durable code workflows — agent sessions · deep research · HITL sagas | user-authored data jobs |
| Our code | the law + the product — receipts ledger · REJECT-SELF · `X-Tenant-ID` binding · Vault · cost attribution · all screens/i18n | pretending to be an execution engine |

### 7.4 Kestra integration shape (W2 PKG-Kestra-adapter) — improve, never wrap

- **Single engine, no fallback:** scrape-schedule firing moves onto Kestra in one atomic flip and
  the in-repo `tick()` dispatch is deleted in the same commit. There is no dev engine and no
  second path; if Kestra is down, scheduled work fails visibly.
- **Improve the adopted engine** where it is weak — first-class plugins in its SPI
  (upstreamable, Apache-2.0, never a fork, never a proxy shim): `voyant.receipt` ·
  `voyant.approve` (REJECT-SELF over its built-in Approval task) · `voyant.cost` · a Vault-scoped
  secrets plugin (fills the OSS gap — its `secret()` is base64 env vars with no
  encryption/audit/ACL).
- **Exactly-once firing:** the `ScheduleFiring` unique-slot law becomes the lock primitive inside
  the plugin — the contract survives as law code, not as a second engine.
- **Until W2 ships** every surface keeps `target: Kestra via PKG-W1 adapter (not shipped)`; the
  product never pretends.

### 7.5 Enforcement

- `scripts/verification/verify_no_fallbacks.py` — CI gate beside `verify_deps_pins.py`: pattern
  class sweep (`except.*: pass` · `or "default"` · `or "system"` · `default_tenant` · swallowed
  returns · `continue_on_error` · dev-mode branches · `fallback` identifiers) with a documented
  allowlist of honest states (§7.1 keep-rows).
- Every removal ships with a test asserting the failure now **fails**.
- The removal worklist is wave P0 (2026-12-17), enumerated in
  `docs/plans/2026-12-16-IMPLEMENTATION-PLAN.md` §12.

## 8. Changelog

- 2026-12-16 · v1 · created from 12-ENGINEERING-STACK, the implementation plan, and the 2026-12-16
  competitive study wave (CR1–CR7 + vendor deep-dives). Kestra adoption decision recorded per the
  user mandate "use what they already built — do not reinvent the wheel".
- 2026-12-17 · v2 · VOY-ARCH-LAW-00 added (no fallbacks · no fakes · no bypasses — fail closed and
  loud) with definitions, seam failure semantics and the single-path engine map (§7.1–7.3). W2
  PKG-Kestra-adapter shaped as improve-not-wrap: SPI plugins, ScheduleFiring-as-lock, runner
  absorption with no fallback path (§7.4). Enforcement gate + P0 removal wave registered (§7.5).
