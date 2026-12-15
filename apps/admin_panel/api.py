"""Voyant Admin Panel — REST API endpoints.

All endpoints require voyant-admin role. Provides management interfaces
for every Voyant domain: jobs, sources, governance, capsules, ontology,
audit, system config, SQL console, search, and scraper.

Structural split (650-line gate): the shared router, boot timestamp and
internal health checks live in api_base, and the endpoint groups in
api_dashboard (dashboard & system overview), api_jobs (jobs & sources),
api_governance (governance & capsules), api_ontology (ontology & audit log),
api_settings (system settings & SQL console) and api_search (search index,
scraper jobs & tenants). This module re-exports every endpoint and internal
helper under its original name and re-exports admin_router; importing it
registers the complete route table in the original order.
"""

from __future__ import annotations

import logging
import time  # noqa: F401
from datetime import UTC, datetime  # noqa: F401

from ninja import Router  # noqa: F401
from ninja.errors import HttpError  # noqa: F401

from apps.admin_panel.schemas import (  # noqa: F401
    AuditLogItem,
    CapsuleActionRequest,
    CapsuleListItem,
    ContractListItem,
    DashboardStats,
    JobActionResponse,
    JobDetail,
    JobListItem,
    ObjectTypeListItem,
    PolicyListItem,
    PropertyListItem,
    QuotaInfo,
    ScraperJobListItem,
    SearchIndexItem,
    SearchIndexRequest,
    ServiceHealth,
    SourceCreateRequest,
    SourceListItem,
    SqlExecuteRequest,
    SqlResult,
    SystemOverview,
    SystemSettingItem,
    SystemSettingUpdate,
    TableInfo,
    TenantInfo,
)
from apps.core.config import get_settings
from apps.core.lib.circuit_breaker import _circuit_breakers  # noqa: F401
from apps.core.lib.trino import get_trino_client  # noqa: F401
from apps.core.middleware import get_tenant_id  # noqa: F401
from apps.core.security.auth import require_role  # noqa: F401

logger = logging.getLogger(__name__)
settings = get_settings()

# Re-exported router, boot timestamp, health checks and endpoints. Import
# order matches the original route registration order.
from apps.admin_panel.api_base import (  # noqa: E402, F401, I001
    _BOOT_TIME,
    _check_kafka,
    _check_milvus,
    _check_minio,
    _check_postgres,
    _check_redis,
    _check_temporal,
    _check_trino,
    _check_vault,
    admin_router,
)
from apps.admin_panel.api_dashboard import get_dashboard  # noqa: E402, F401
from apps.admin_panel.api_jobs import (  # noqa: E402, F401
    cancel_job,
    create_source,
    delete_source,
    get_job_detail,
    list_jobs,
    list_sources,
    reset_job,
)
from apps.admin_panel.api_governance import (  # noqa: E402, F401
    activate_capsule,
    archive_capsule,
    list_capsules,
    list_contracts,
    list_policies,
    list_quotas,
    suspend_capsule,
)
from apps.admin_panel.api_ontology import (  # noqa: E402, F401
    list_audit_logs,
    list_link_types,
    list_object_types,
    list_properties,
)
from apps.admin_panel.api_settings import (  # noqa: E402, F401
    execute_sql,
    list_settings,
    list_tables,
    update_setting,
)
from apps.admin_panel.api_search import (  # noqa: E402, F401
    delete_index_item,
    index_document,
    list_scraper_jobs,
    list_tenants,
    search_index,
)
