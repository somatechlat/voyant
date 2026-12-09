# Voyant SDKs

Handwritten client libraries for the Voyant REST API (`/v1/...` routes).
They are not published to any package registry and have no packaging
metadata: **copy the code into your project**. Coverage differs per
language — see each section below.

All three clients share the same conventions:

- `baseUrl` is the server root (e.g. `http://localhost:8000`); methods
  call `/v1/...` routes against it.
- Authentication: bearer token sent as `Authorization: Bearer <token>`.
- Multi-tenancy: optional `X-Tenant-ID` header.
- Errors: `VoyantAPIError` (Python, TypeScript) / `APIError` (Go) carry
  the HTTP status code and response detail.

## Python — `sdk/python/voyant/`

Single module (`voyant/client.py`) plus `voyant/__init__.py`.
Only dependency: [`httpx`](https://www.python-httpx.org/).

Install: copy `sdk/python/voyant/` into your project (or onto
`PYTHONPATH`). There is no `pyproject.toml`/`setup.py` here, so
`pip install -e sdk/python/` does **not** work.

```python
from voyant import VoyantClient

client = VoyantClient(
    base_url="http://localhost:8000",
    token="your-bearer-token",
    tenant_id="my-tenant",  # optional
)

sources = client.sources.list()
result = client.sql.query("SELECT * FROM users LIMIT 10", limit=10)
types = client.ontology.list_types()
client.close()
```

Coverage: 129 methods — `sources` (7), `jobs` (7), `artifacts` (2),
`sql` (3), `ontology` (24), `scraper` (18), `ml` (17), `governance`
(13), `auth` (5), `search` (4), `intent` (6), `capsules` (7),
`discovery` (4), `admin` (10), plus client `close()`/`health()`.

## TypeScript — `sdk/typescript/src/index.ts`

One self-contained module; uses the global `fetch` (Node 18+/browsers).
There is no npm package.

Install: copy `sdk/typescript/src/index.ts` into your project source,
e.g. as `src/voyant-sdk.ts`, and import it from there.

```typescript
import { VoyantClient } from "./voyant-sdk";

const client = new VoyantClient({
  baseUrl: "http://localhost:8000",
  token: "your-bearer-token",
  tenantId: "my-tenant", // optional
});

const sources = await client.sources.list();
const result = await client.sql.query("SELECT * FROM users LIMIT 10", { limit: 10 });
const types = await client.ontology.listTypes();
```

Coverage: 77 resource methods — `sources` (7), `jobs` (7), `sql` (3),
`ontology` (17), `scraper` (10), `ml` (9), `governance` (6), `auth` (4),
`search` (3), `capsules` (6), `admin` (5), plus `client.health()`.
It is a subset of the Python client (no `artifacts`, `intent`, or
`discovery` namespaces).

## Go — `sdk/go/`

A Go module (`github.com/voyant-data/voyant-go-sdk`, Go 1.22) with no
external dependencies. Copy the package into your project or vendor it.

```go
client := voyant.NewClient("http://localhost:8000", "your-api-key")
types, err := client.Ontology.ListTypes(ctx, nil)
models, err := client.ML.ListModels(ctx, nil)
workflows, err := client.Scraper.ListWorkflows(ctx, nil)
```

Coverage: 56 service methods — `Ontology` (23), `ML` (17), `Scraper`
(16), plus `client.Health()`. It is a subset of the Python client (no
sources, jobs, sql, governance, auth, search, capsules, or admin).

## Java

Removed. The previous Java client did not compile (it referenced a
nonexistent `ScraperService`) and has been deleted. A generated SDK is
planned separately; nothing Java-related ships in this directory today.
