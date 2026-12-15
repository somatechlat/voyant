# Dashboard and Scripts Module

> **Source date**: 2026-12-08 (verified against the 2026-12-08 code audit)
> **Files examined**: `dashboard/`, `scripts/`

## Overview

The dashboard and scripts module covers two non-server components:

1. **Dashboard** (`dashboard/`) — A client-side web UI built with Lit 3 + Vite, validated by Playwright end-to-end tests
2. **Scripts** (`scripts/`) — Development, operations, verification, and example scripts

---

## Dashboard (`dashboard/`)

### Technology Stack

| Component | Technology | Version |
|---|---|---|
| Framework | Lit (Web Components) | ^3.3.2 |
| Router | Hand-rolled (in `src/main.ts`) | — |
| CSS | Tailwind (via CDN) | — |
| Charts | ECharts | ^6.1.0 |
| Editor | Monaco | ^0.56.0 |
| Build | Vite | ^7.3.0 |
| Runtime | Bun | Latest |
| Language | TypeScript | ^5 |
| E2E tests | Playwright (+ axe-core a11y) | ^1.63.0 |

### Configuration

**`package.json`**: Private module, ESM (`"type": "module"`). Entry point `index.html` → `src/main.ts`.

**`vite.config.ts`**: Dev server on port 3000 (host `0.0.0.0`), build output to `dist/`.

**`Dockerfile`**: Container build for production deployment.

**`nginx.conf`**: Nginx configuration for serving the built dashboard.

### Source Structure

```
dashboard/src/
├── main.ts                    # Application entry point (hand-rolled router)
├── styles/                    # CSS/style definitions
├── lib/                       # Client helpers (API client, keyboard, etc.)
├── components/                # 9 shared components (see below)
└── views/                     # 26 views (see below)
```

### Components

The 2026-12-08 dead-code cleanup removed the old `saas-glass-modal`,
`saas-infra-card`, `saas-layout`, `saas-stat-card`, `saas-status-dot` and the
`voyant-command-palette`/`voyant-error-boundary`/`voyant-skeleton`/
`voyant-theme-toggle`/`voyant-toast`/`voyant-virtual-list` set. The surviving
shared components are:

| Component | File |
|---|---|
| `saas-sidebar` | `saas-sidebar.ts` |
| `voyant-browser-canvas` | `voyant-browser-canvas.ts` |
| `voyant-chart` | `voyant-chart.ts` |
| `voyant-data-table` | `voyant-data-table.ts` |
| `voyant-detail-panel` | `voyant-detail-panel.ts` |
| `voyant-graph-view` | `voyant-graph-view.ts` |
| `voyant-metric-card` | `voyant-metric-card.ts` |
| `voyant-monaco-editor` | `voyant-monaco-editor.ts` |
| `voyant-pivot-table` | `voyant-pivot-table.ts` |

### Views

26 views under `dashboard/src/views/`: `view-agents`, `view-alerting`,
`view-approvals`, `view-audit`, `view-capsules`, `view-connectors`,
`view-dashboard`, `view-dashboards`, `view-features`,
`view-governance`, `view-jobs`, `view-login`, `view-mcp`, `view-models`,
`view-notifications`, `view-ontology`, `view-pipelines`, `view-scraper`,
`view-search`, `view-settings`, `view-sources`, `view-sql`, `view-streaming`,
`view-tenants`, `view-webhooks`, `view-workspaces`.

Note: `view-drift.ts` (drift-detection stack) was deleted with its backing
`/ml/deployments/{id}/drift` endpoints; earlier docs counted it as a 27th
view. Drift monitoring is not a current capability.

### Testing

- `playwright.config.ts` + `dashboard/e2e/` — Playwright end-to-end tests
  (`bun run test:e2e`), including axe-core accessibility checks.
- `scripts/test_dashboard_ui.py` — UI verification script.

### Build and Deployment

```bash
# Development
cd dashboard && bun install && bun run dev

# Production build
cd dashboard && bun run build  # outputs to dist/

# E2E
cd dashboard && bun run test:e2e

# Docker
docker build -f dashboard/Dockerfile .
```

---

## Scripts (`scripts/`)

### Directory Structure

```
scripts/
├── README.md
├── dev/                  # Development scripts
│   ├── dev.sh            # Development server launcher
│   └── wait-for-stack.sh # Wait for dependencies to be ready
├── ops/                  # Operations scripts
│   ├── backup-cron.sh    # Backup cron helper
│   ├── debug_imports.py  # Debug Python import issues
│   ├── deploy_spicedb_schema.py  # Deploy SpiceDB authorization schema
│   ├── RUNBOOK.md        # Operational runbook
│   └── voyant.sh         # Service control helper
├── verification/         # Integration verification scripts
│   ├── check_doc_truth.py        # Verify doc numbers against code ground truth
│   ├── doc_counts.json           # Recorded measured counts
│   ├── verify_doc_counts.py      # Verify recorded doc counts
│   ├── verify_benchmark.py       # Verify benchmark workflow
│   ├── verify_circuit_breakers.py # Verify circuit breaker patterns
│   ├── verify_cleaning.py        # Verify data cleaning operations
│   ├── verify_discovery.py       # Verify service discovery
│   ├── verify_ml.py              # Verify ML pipeline
│   ├── verify_observability.py   # Verify observability setup
│   ├── verify_operational.py     # Verify operational workflows
│   └── verify_vault.py           # Verify Vault secrets integration
├── test_dashboard_ui.py  # Dashboard UI verification
├── sql/                  # SQL initialization
│   └── init-db.sql       # Database initialization script
└── examples/             # Example scripts
    ├── example_compras_publicas.py  # Public procurement scraping example
    ├── example_mcp_deep_archive.py  # MCP deep archive example
    ├── example_search_ai.py         # AI search example
    └── patiotuerca/                 # PatioTuercа crawling example (package)
```

### Development Scripts (`scripts/dev/`)

| Script | Description |
|---|---|
| `dev.sh` | Starts the development server stack |
| `wait-for-stack.sh` | Waits for infrastructure dependencies (DB, Redis, Temporal, etc.) to become available before starting the application |

### Operations Scripts (`scripts/ops/`)

| Script | Description |
|---|---|
| `backup-cron.sh` | Scheduled backup helper |
| `debug_imports.py` | Diagnostic tool for debugging Python import chain issues |
| `deploy_spicedb_schema.py` | Deploys the SpiceDB authorization schema (relations, permissions) |
| `RUNBOOK.md` | Operational runbook |
| `voyant.sh` | Service control helper |

### Verification Scripts (`scripts/verification/`)

Automated verification scripts for validating subsystem integration and
documentation honesty:

| Script | Target |
|---|---|
| `check_doc_truth.py` | Numeric documentation claims vs measured code ground truth |
| `verify_doc_counts.py` | Recorded counts in `doc_counts.json` |
| `verify_benchmark.py` | Benchmark workflow execution |
| `verify_circuit_breakers.py` | Circuit breaker pattern implementation |
| `verify_cleaning.py` | Data cleaning pipeline |
| `verify_discovery.py` | Service discovery subsystem |
| `verify_ml.py` | Machine learning pipeline |
| `verify_observability.py` | Observability setup (metrics, logging) |
| `verify_operational.py` | Operational workflows (anomaly detection, sentiment, etc.) |
| `verify_vault.py` | HashiCorp Vault secrets integration |

### SQL Scripts (`scripts/sql/`)

| Script | Description |
|---|---|
| `init-db.sql` | Database initialization DDL |

### Example Scripts (`scripts/examples/`)

| Script | Description |
|---|---|
| `example_compras_publicas.py` | Scraping example for public procurement data |
| `example_mcp_deep_archive.py` | MCP tool usage for deep archival scraping |
| `example_search_ai.py` | AI-powered search example |
| `patiotuerca/` | Web crawling example for PatioTuercа site (crawl + extractors + transformers + loaders) |

---

## Dependencies

### Dashboard
- **Lit** — Web Components framework
- **Vite** — Build tool and dev server
- **Bun** — JavaScript runtime and package manager
- **Tailwind (CDN)** — Utility-first CSS
- **nginx** — Production serving

### Scripts
- **Python** — All verification and ops scripts
- **Bash** — Dev and wait scripts
- **SpiceDB** — Authorization schema deployment
- **HashiCorp Vault** — Secrets verification
