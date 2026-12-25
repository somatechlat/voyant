"""AC tests for the template gallery's tenant law + honest empty state.

Task 2 of the M4 backend round (Web Data Console, 06-family). The 06b chapter
(``docs/design/screens/06b-scraper-templates.md``) says the honest empty
state IS the correct current truth — §6 ``empty`` row ("The catalog is empty
on this install — 52 prebuilt definitions ship in code, but the gallery fills
only when a template is published… **Never** render the mockup's bundle rows
as data"), §10 gap register ("**no seed command** — the DB-backed gallery
(``ScrapeTemplate`` table) is empty until populated"), AC-06B-002 ("a fresh
install never shows them as available data") and AC-06B-006 ("DB rows (seed
gap) vs 52 code definitions"). So no seed data ships here: the gallery is
left honest-empty and these tests pin that truth plus the tenant law the
fresh-tenant contract demands.

Tenant law (fresh-tenant fail-closed contract — ``tenant_scope.require_tenant_id``):
every data-plane surface resolves the tenant fail-closed — missing/blank
``X-Tenant-ID`` ⇒ 400 refusal (never a shared ``default`` fallback) and a
foreign row is a 404 (the family refusal shape), never a cross-tenant read.

AC bindings (registry rows are the lead's — ``tests/ac_registry/**`` and
``scripts/verification/**`` are not touched here):

AC-06B-001 · "…search ('paste a URL or describe') over the DB template catalog
with provenance-labeled ranking … Ranking lane is labeled (deterministic,
zero LLM) and tenant-scoped…"  → search is tenant-scoped here.

AC-06B-002 · "…a fresh install never shows them as available data."

AC-06B-006 · "The gallery states catalog provenance honestly: DB rows (seed
gap) vs 52 code definitions…"
"""

from __future__ import annotations

import json

import pytest
from django.test import Client

from apps.scraper.models import ScrapeJob, ScrapeTemplate
from apps.scraper.template_api import execute_template
from tests.auth_support import TokenSession, jwks_patched

# ---------------------------------------------------------------------------
# Test-database isolation for this module (mirrors
# tests/scraper/test_scheduler_runner.py — the default test database is
# shared with other suites run in parallel).
# ---------------------------------------------------------------------------
_TEST_DB_NAME = "test_voyant_scraper_template_scope"
from django.conf import settings as _django_settings  # noqa: E402
from django.db import connections as _django_connections  # noqa: E402

_default_database = _django_settings.DATABASES.get("default", {})
_default_database.setdefault("TEST", {})["NAME"] = _TEST_DB_NAME
for _conn in _django_connections.all():
    _test_cfg = {**_conn.settings_dict.get("TEST", {}), **_default_database["TEST"]}
    _conn.settings_dict.update({**_default_database, "TEST": _test_cfg})

pytestmark = pytest.mark.django_db

BASE = "/v1/scraper"
TENANT_A = "tenant-templates-a"
TENANT_B = "tenant-templates-b"

#: Real RS256 identities (VOY-ARCH-LAW-00): the bare X-Tenant-ID header-trust
#: convention is gone — every request authenticates with a genuinely signed,
#: genuinely validated token whose tenant claim matches its header.
_TOKENS = TokenSession()


@pytest.fixture(autouse=True)
def _real_identity_boundary():
    """The IdP key-document stand-in is active for every test here; minted
    principals are unbound at teardown (tests/auth_support.py)."""
    with jwks_patched():
        yield
        _TOKENS.unbind()


def _identity(tenant: str) -> dict[str, str]:
    return _TOKENS.headers(tenant=tenant, uid=f"u-{tenant}", bind_context=False)


def _auth_only() -> dict[str, str]:
    """A real identity that states NO tenant claim.

    The fail-closed tenant surface must reject it with the named 400 —
    never a shared ``default`` fallback.
    """
    return {"Authorization": _identity(TENANT_A)["Authorization"]}


def _make_template(
    tenant_id: str, name: str = "Public URL listing", category: str = "listings"
) -> ScrapeTemplate:
    return ScrapeTemplate.objects.create(
        tenant_id=tenant_id,
        name=name,
        site_pattern="example.com",
        category=category,
        status="active",
        workflow=[{"action": "navigate", "url": "https://example.com/{{path}}"}],
        selectors={"title": "h1"},
        options={},
    )


def _get(path: str, tenant: str | None = TENANT_A) -> dict:
    client = Client()
    headers = _identity(tenant) if tenant is not None else _auth_only()
    response = client.get(path, headers=headers)
    return {"status": response.status_code, "json": response.json()}


# ---------------------------------------------------------------------------
# 1. Fail-closed tenant resolution — missing X-Tenant-ID ⇒ 400, never a
#    shared "default" fallback
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("get", f"{BASE}/templates", None),
        ("get", f"{BASE}/templates/categories", None),
        ("get", f"{BASE}/templates/search?q=x", None),
        ("get", f"{BASE}/templates/validate", None),
        ("get", f"{BASE}/templates/00000000-0000-0000-0000-000000000000", None),
        ("get", f"{BASE}/templates/00000000-0000-0000-0000-000000000000/preview", None),
        ("post", f"{BASE}/templates/00000000-0000-0000-0000-000000000000/run", {}),
        ("get", f"{BASE}/jobs", None),
        ("get", f"{BASE}/jobs/00000000-0000-0000-0000-000000000000/audit", None),
        ("get", f"{BASE}/jobs/00000000-0000-0000-0000-000000000000/audit/live", None),
        ("get", f"{BASE}/jobs/00000000-0000-0000-0000-000000000000/results", None),
    ],
)
def test_missing_tenant_header_is_400_on_every_surface(method, path, payload):
    # A REAL identity that states no tenant claim (VOY-ARCH-LAW-00): the
    # fail-closed tenant surface rejects it 400 — nothing assumed, no default
    # tenant substituted.
    client = Client()
    headers = _auth_only()
    if method == "get":
        response = client.get(path, headers=headers)
    else:
        response = client.post(
            path, data=json.dumps(payload), content_type="application/json", headers=headers
        )
    assert response.status_code == 400


def test_run_never_falls_back_to_shared_default_tenant():
    """The banned shared-``default`` fallback is gone: a real identity with no
    tenant claim ⇒ 400 and no job row is created under a default tenant."""
    template = _make_template(TENANT_A)
    client = Client()
    response = client.post(
        f"{BASE}/templates/{template.id}/run",
        data=json.dumps({"parameters": {"path": "listings/1"}}),
        content_type="application/json",
        headers=_auth_only(),
    )
    assert response.status_code == 400
    assert not ScrapeJob.objects.filter(tenant_id="default").exists()
    assert not ScrapeJob.objects.exists()


# ---------------------------------------------------------------------------
# 2. Honest empty gallery (AC-06B-002 / AC-06B-006) + tenant-scoped catalog
# ---------------------------------------------------------------------------


def test_gallery_is_honest_empty_on_a_fresh_tenant():
    """No seed data ships (06b §6/§10 truth): a tenant's gallery fills only
    when templates are published into THAT tenant."""
    _make_template(TENANT_A)  # another tenant's rows must not show up
    result = _get(f"{BASE}/templates", tenant=TENANT_B)
    assert result["status"] == 200
    assert result["json"] == []


def test_list_search_categories_and_validate_are_tenant_scoped():
    _make_template(TENANT_A, name="Public URL listing", category="listings")
    _make_template(TENANT_A, name="Directory entries", category="directory")
    _make_template(TENANT_B, name="Other tenant template", category="misc")

    listed_a = _get(f"{BASE}/templates", tenant=TENANT_A)
    listed_b = _get(f"{BASE}/templates", tenant=TENANT_B)
    assert len(listed_a["json"]) == 2
    assert len(listed_b["json"]) == 1
    assert listed_b["json"][0]["name"] == "Other tenant template"

    searched = _get(f"{BASE}/templates/search?q=listing", tenant=TENANT_A)
    assert [t["name"] for t in searched["json"]] == ["Public URL listing"]
    searched_b = _get(f"{BASE}/templates/search?q=listing", tenant=TENANT_B)
    assert searched_b["json"] == []

    categories = _get(f"{BASE}/templates/categories", tenant=TENANT_A)
    assert {c["category"]: c["count"] for c in categories["json"]} == {
        "listings": 1,
        "directory": 1,
    }

    validated = _get(f"{BASE}/templates/validate", tenant=TENANT_A)
    assert validated["json"]["total_in_db"] == 2
    validated_b = _get(f"{BASE}/templates/validate", tenant=TENANT_B)
    assert validated_b["json"]["total_in_db"] == 1
    # The code definitions are product code and counted globally by design —
    # exactly the 52 the honesty footnote (AC-06B-006) names.
    assert validated["json"]["total_definitions"] == 52


def test_template_detail_and_preview_are_404_cross_tenant():
    template = _make_template(TENANT_A)
    detail = _get(f"{BASE}/templates/{template.id}", tenant=TENANT_B)
    assert detail["status"] == 404
    preview = _get(f"{BASE}/templates/{template.id}/preview", tenant=TENANT_B)
    assert preview["status"] == 404
    own = _get(f"{BASE}/templates/{template.id}", tenant=TENANT_A)
    assert own["status"] == 200
    assert own["json"]["id"] == str(template.id)


def test_template_run_is_404_cross_tenant_without_side_effects():
    template = _make_template(TENANT_A)
    client = Client()
    response = client.post(
        f"{BASE}/templates/{template.id}/run",
        data=json.dumps({"parameters": {"path": "listings/1"}}),
        content_type="application/json",
        headers=_identity(TENANT_B),
    )
    assert response.status_code == 404
    assert not ScrapeJob.objects.exists()


def test_template_run_creates_the_job_under_the_callers_tenant(monkeypatch):
    """The happy path keeps the tenant law end-to-end: the job rows carry the
    caller's tenant (identity law: job_id = ScrapeJob PK)."""
    monkeypatch.setattr("apps.scraper.security.validate_urls", lambda urls: list(urls))
    captured: dict = {}
    monkeypatch.setattr(
        "apps.scraper.template_api._start_workflow_sync",
        lambda workflow_run, args, workflow_id, task_queue: captured.update(args),
    )
    template = _make_template(TENANT_A)

    client = Client()
    response = client.post(
        f"{BASE}/templates/{template.id}/run",
        data=json.dumps({"parameters": {"path": "listings/1"}}),
        content_type="application/json",
        headers=_identity(TENANT_A),
    )

    assert response.status_code == 200
    body = response.json()
    job = ScrapeJob.objects.get(job_id=body["job_id"])
    assert job.tenant_id == TENANT_A
    assert captured["tenant_id"] == TENANT_A
    assert captured["job_id"] == str(job.job_id)


# ---------------------------------------------------------------------------
# 3. Job surfaces are tenant-scoped (jobs list / results / audit)
# ---------------------------------------------------------------------------


def test_job_surfaces_are_tenant_scoped():
    job_a = ScrapeJob.objects.create(tenant_id=TENANT_A, urls=["https://a.test/"])
    ScrapeJob.objects.create(tenant_id=TENANT_B, urls=["https://b.test/"])

    listed = _get(f"{BASE}/jobs", tenant=TENANT_A)
    assert [j["job_id"] for j in listed["json"]] == [str(job_a.job_id)]

    for suffix in ("results", "audit", "audit/live"):
        foreign = _get(f"{BASE}/jobs/{job_a.job_id}/{suffix}", tenant=TENANT_B)
        assert foreign["status"] == 404, suffix
        own = _get(f"{BASE}/jobs/{job_a.job_id}/{suffix}", tenant=TENANT_A)
        assert own["status"] == 200, suffix


# ---------------------------------------------------------------------------
# 4. execute_template service surface — fail-closed tenant identity
# ---------------------------------------------------------------------------


def test_execute_template_refuses_blank_tenant():
    template = _make_template(TENANT_A)
    from ninja.errors import HttpError

    with pytest.raises(HttpError) as exc_info:
        execute_template(str(template.id), {}, "")
    assert exc_info.value.status_code == 400
    with pytest.raises(HttpError) as exc_info:
        execute_template(str(template.id), {}, "   ")
    assert exc_info.value.status_code == 400
    assert not ScrapeJob.objects.exists()


def test_execute_template_is_404_cross_tenant():
    template = _make_template(TENANT_A)
    from ninja.errors import HttpError

    with pytest.raises(HttpError) as exc_info:
        execute_template(str(template.id), {"path": "x"}, TENANT_B)
    assert exc_info.value.status_code == 404
    assert not ScrapeJob.objects.exists()
