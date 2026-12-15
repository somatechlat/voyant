"""ScrapeProxy and ScrapeFingerprint endpoints for the v4.0 scraper API."""

from django.shortcuts import get_object_or_404
from ninja import Schema

from apps.core.security.auth import require_permission

from .api_core import scraper_v2_router
from .tenant_scope import require_tenant_id

# ---------------------------------------------------------------------------
# ScrapeProxy Schemas & Endpoints
# ---------------------------------------------------------------------------


class ProxyCreateSchema(Schema):
    proxy_type: str = "residential"
    provider: str
    endpoints: list[str] = []
    rotation_strategy: str = "per_request"
    is_active: bool = True


class ProxyUpdateSchema(Schema):
    proxy_type: str | None = None
    provider: str | None = None
    endpoints: list[str] | None = None
    rotation_strategy: str | None = None
    is_active: bool | None = None


class ProxyResponseSchema(Schema):
    id: str
    proxy_type: str
    provider: str
    endpoints: list[str]
    rotation_strategy: str
    is_active: bool
    created_at: str
    updated_at: str


@scraper_v2_router.post(
    "/proxies",
    response={201: ProxyResponseSchema},
    auth=require_permission("write:jobs"),
)
def create_proxy(request, payload: ProxyCreateSchema):
    from .models import ScrapeProxy

    tenant_id = require_tenant_id(request)
    proxy = ScrapeProxy.objects.create(
        tenant_id=tenant_id,
        proxy_type=payload.proxy_type,
        provider=payload.provider,
        endpoints=payload.endpoints,
        rotation_strategy=payload.rotation_strategy,
        is_active=payload.is_active,
    )
    return 201, {
        "id": str(proxy.id),
        "proxy_type": proxy.proxy_type,
        "provider": proxy.provider,
        "endpoints": proxy.endpoints,
        "rotation_strategy": proxy.rotation_strategy,
        "is_active": proxy.is_active,
        "created_at": proxy.created_at.isoformat(),
        "updated_at": proxy.updated_at.isoformat(),
    }


@scraper_v2_router.get("/proxies")
def list_proxies(
    request,
    proxy_type: str | None = None,
    provider: str | None = None,
    is_active: bool | None = None,
    limit: int = 100,
):
    from .models import ScrapeProxy

    tenant_id = require_tenant_id(request)
    qs = ScrapeProxy.objects.filter(tenant_id=tenant_id)
    if proxy_type:
        qs = qs.filter(proxy_type=proxy_type)
    if provider:
        qs = qs.filter(provider=provider)
    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    return [
        {
            "id": str(p.id),
            "proxy_type": p.proxy_type,
            "provider": p.provider,
            "endpoints": p.endpoints,
            "rotation_strategy": p.rotation_strategy,
            "is_active": p.is_active,
            "created_at": p.created_at.isoformat(),
            "updated_at": p.updated_at.isoformat(),
        }
        for p in qs[:limit]
    ]


@scraper_v2_router.get("/proxies/{proxy_id}", response=ProxyResponseSchema)
def get_proxy(request, proxy_id: str):
    from .models import ScrapeProxy

    tenant_id = require_tenant_id(request)
    proxy = get_object_or_404(ScrapeProxy, id=proxy_id, tenant_id=tenant_id)
    return {
        "id": str(proxy.id),
        "proxy_type": proxy.proxy_type,
        "provider": proxy.provider,
        "endpoints": proxy.endpoints,
        "rotation_strategy": proxy.rotation_strategy,
        "is_active": proxy.is_active,
        "created_at": proxy.created_at.isoformat(),
        "updated_at": proxy.updated_at.isoformat(),
    }


@scraper_v2_router.put(
    "/proxies/{proxy_id}",
    response=ProxyResponseSchema,
    auth=require_permission("write:jobs"),
)
def update_proxy(request, proxy_id: str, payload: ProxyUpdateSchema):
    from .models import ScrapeProxy

    tenant_id = require_tenant_id(request)
    proxy = get_object_or_404(ScrapeProxy, id=proxy_id, tenant_id=tenant_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(proxy, field, value)
    proxy.save()
    return {
        "id": str(proxy.id),
        "proxy_type": proxy.proxy_type,
        "provider": proxy.provider,
        "endpoints": proxy.endpoints,
        "rotation_strategy": proxy.rotation_strategy,
        "is_active": proxy.is_active,
        "created_at": proxy.created_at.isoformat(),
        "updated_at": proxy.updated_at.isoformat(),
    }


@scraper_v2_router.delete(
    "/proxies/{proxy_id}",
    auth=require_permission("write:jobs"),
)
def delete_proxy(request, proxy_id: str):
    from .models import ScrapeProxy

    tenant_id = require_tenant_id(request)
    proxy = get_object_or_404(ScrapeProxy, id=proxy_id, tenant_id=tenant_id)
    proxy.delete()
    return {"deleted": True, "id": proxy_id}


# ---------------------------------------------------------------------------
# ScrapeFingerprint Schemas & Endpoints
# ---------------------------------------------------------------------------


class FingerprintCreateSchema(Schema):
    user_agent: str
    viewport_width: int = 1920
    viewport_height: int = 1080
    webgl_vendor: str = ""
    webgl_renderer: str = ""


class FingerprintUpdateSchema(Schema):
    user_agent: str | None = None
    viewport_width: int | None = None
    viewport_height: int | None = None
    webgl_vendor: str | None = None
    webgl_renderer: str | None = None


class FingerprintResponseSchema(Schema):
    id: str
    user_agent: str
    viewport_width: int
    viewport_height: int
    webgl_vendor: str
    webgl_renderer: str
    created_at: str
    updated_at: str


class FingerprintGeneratedSchema(FingerprintResponseSchema):
    """Response of ``POST /fingerprints/generate``.

    The stored fingerprint fields plus the complete
    ``BrowserFingerprint.to_dict()`` randomizer output — every key the
    handler returns is declared here so the response schema and the
    returned payload match exactly.
    """

    platform: str
    languages: list[str]
    hardware_concurrency: int
    device_memory: int
    color_depth: int
    pixel_depth: int
    device_pixel_ratio: float
    canvas_noise_seed: float
    audio_noise_seed: float


@scraper_v2_router.post(
    "/fingerprints",
    response={201: FingerprintResponseSchema},
    auth=require_permission("write:jobs"),
)
def create_fingerprint(request, payload: FingerprintCreateSchema):
    from .models import ScrapeFingerprint

    tenant_id = require_tenant_id(request)
    fp = ScrapeFingerprint.objects.create(
        tenant_id=tenant_id,
        user_agent=payload.user_agent,
        viewport_width=payload.viewport_width,
        viewport_height=payload.viewport_height,
        webgl_vendor=payload.webgl_vendor,
        webgl_renderer=payload.webgl_renderer,
    )
    return 201, {
        "id": str(fp.id),
        "user_agent": fp.user_agent,
        "viewport_width": fp.viewport_width,
        "viewport_height": fp.viewport_height,
        "webgl_vendor": fp.webgl_vendor,
        "webgl_renderer": fp.webgl_renderer,
        "created_at": fp.created_at.isoformat(),
        "updated_at": fp.updated_at.isoformat(),
    }


@scraper_v2_router.get("/fingerprints")
def list_fingerprints(request, limit: int = 100):
    from .models import ScrapeFingerprint

    tenant_id = require_tenant_id(request)
    qs = ScrapeFingerprint.objects.filter(tenant_id=tenant_id)[:limit]
    return [
        {
            "id": str(fp.id),
            "user_agent": fp.user_agent,
            "viewport_width": fp.viewport_width,
            "viewport_height": fp.viewport_height,
            "webgl_vendor": fp.webgl_vendor,
            "webgl_renderer": fp.webgl_renderer,
            "created_at": fp.created_at.isoformat(),
            "updated_at": fp.updated_at.isoformat(),
        }
        for fp in qs
    ]


# NOTE (route order): django-ninja registers one URL pattern per path in
# registration order, and the first matching pattern handles the request.
# ``/fingerprints/generate`` MUST therefore be registered before
# ``/fingerprints/{fingerprint_id}``, otherwise ``generate`` is captured as a
# fingerprint id and the request is answered with 405 Method Not Allowed.
# The 201 response schema must be declared explicitly: django-ninja raises
# ConfigError (-> 500) when a handler returns a status that is not in its
# response map.
@scraper_v2_router.post(
    "/fingerprints/generate",
    response={201: FingerprintGeneratedSchema},
    auth=require_permission("write:jobs"),
)
def generate_fingerprint_endpoint(request):
    """Generate a random browser fingerprint and persist it.

    Returns the full fingerprint data (user-agent, viewport, WebGL,
    canvas/audio noise seeds, etc.) using the BrowserFingerprint
    randomizer.  The fingerprint is also saved to the database, scoped to
    the caller's tenant.
    """
    from .services.fingerprint import BrowserFingerprint

    tenant_id = require_tenant_id(request)
    fp_obj = BrowserFingerprint.random()
    data = fp_obj.to_dict()

    # Persist to database
    from .models import ScrapeFingerprint

    db_fp = ScrapeFingerprint.objects.create(
        tenant_id=tenant_id,
        user_agent=data["user_agent"],
        viewport_width=data["viewport_width"],
        viewport_height=data["viewport_height"],
        webgl_vendor=data["webgl_vendor"],
        webgl_renderer=data["webgl_renderer"],
    )

    return 201, {
        "id": str(db_fp.id),
        **data,
        "created_at": db_fp.created_at.isoformat(),
        "updated_at": db_fp.updated_at.isoformat(),
    }


@scraper_v2_router.get(
    "/fingerprints/{fingerprint_id}",
    response=FingerprintResponseSchema,
)
def get_fingerprint(request, fingerprint_id: str):
    from .models import ScrapeFingerprint

    tenant_id = require_tenant_id(request)
    fp = get_object_or_404(
        ScrapeFingerprint, id=fingerprint_id, tenant_id=tenant_id
    )
    return {
        "id": str(fp.id),
        "user_agent": fp.user_agent,
        "viewport_width": fp.viewport_width,
        "viewport_height": fp.viewport_height,
        "webgl_vendor": fp.webgl_vendor,
        "webgl_renderer": fp.webgl_renderer,
        "created_at": fp.created_at.isoformat(),
        "updated_at": fp.updated_at.isoformat(),
    }


@scraper_v2_router.put(
    "/fingerprints/{fingerprint_id}",
    response=FingerprintResponseSchema,
    auth=require_permission("write:jobs"),
)
def update_fingerprint(request, fingerprint_id: str, payload: FingerprintUpdateSchema):
    from .models import ScrapeFingerprint

    tenant_id = require_tenant_id(request)
    fp = get_object_or_404(
        ScrapeFingerprint, id=fingerprint_id, tenant_id=tenant_id
    )
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(fp, field, value)
    fp.save()
    return {
        "id": str(fp.id),
        "user_agent": fp.user_agent,
        "viewport_width": fp.viewport_width,
        "viewport_height": fp.viewport_height,
        "webgl_vendor": fp.webgl_vendor,
        "webgl_renderer": fp.webgl_renderer,
        "created_at": fp.created_at.isoformat(),
        "updated_at": fp.updated_at.isoformat(),
    }


@scraper_v2_router.delete(
    "/fingerprints/{fingerprint_id}",
    auth=require_permission("write:jobs"),
)
def delete_fingerprint(request, fingerprint_id: str):
    from .models import ScrapeFingerprint

    tenant_id = require_tenant_id(request)
    fp = get_object_or_404(
        ScrapeFingerprint, id=fingerprint_id, tenant_id=tenant_id
    )
    fp.delete()
    return {"deleted": True, "id": fingerprint_id}
