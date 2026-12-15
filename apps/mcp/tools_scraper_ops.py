"""
Voyant MCP — Scraper Operations & AI Integration Tools (13 tools).

Agent-accessible scraper operations:
  - Template: list, run
  - Task: create, run, status
  - Workflow: create, run
  - AI: generate (NL→scraper), match (URL→template)
  - Export: multi-format export
  - Stream: JSONL streaming
  - Skill: list, execute

All tools delegate to existing models and services — zero duplicated logic.

Structural split (650-line gate): the tool implementations now live in the
sibling modules tools_scraper_ops_jobs (tools 1-7), tools_scraper_ops_ai
(tools 8-9 + NL helpers), tools_scraper_ops_export (tools 10-11) and
tools_scraper_ops_skills (tools 12-13). This module re-exports every tool and
helper under its original name; importing it registers all 13 MCP tools in
the original order.
"""

import json  # noqa: F401
import logging
from urllib.parse import urlparse  # noqa: F401

from django_mcp import mcp_app  # noqa: F401

from apps.core.api_utils import run_async  # noqa: F401
from apps.core.config import get_settings
from apps.core.lib.temporal_client import get_temporal_client  # noqa: F401
from apps.mcp.tools_core import _tenant  # noqa: F401

logger = logging.getLogger(__name__)
settings = get_settings()

# Re-exported tools. Import order matches the original MCP registration order.
from apps.mcp.tools_scraper_ops_jobs import (  # noqa: E402, F401, I001
    tool_scraper_task_create,
    tool_scraper_task_run,
    tool_scraper_task_status,
    tool_scraper_template_list,
    tool_scraper_template_run,
    tool_scraper_workflow_create,
    tool_scraper_workflow_run,
)
from apps.mcp.tools_scraper_ops_ai import (  # noqa: E402, F401
    _extract_domain_hints,
    _extract_search_terms,
    _generate_generic_config,
    tool_scraper_ai_generate,
    tool_scraper_ai_match,
)
from apps.mcp.tools_scraper_ops_export import (  # noqa: E402, F401
    tool_scraper_export,
    tool_scraper_stream,
)
from apps.mcp.tools_scraper_ops_skills import (  # noqa: E402, F401
    tool_scraper_skill_execute,
    tool_scraper_skill_list,
)
