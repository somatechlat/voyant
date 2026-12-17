"""Tool risk classes for guardrail policies (VOY-24-003 · 09 §133 risk class).

The guardrail vocabulary is bound to the corpus: ``destructive · delete ·
secrets`` (``docs/design/screens/24-agent-ops.md`` §5) over the per-tool risk
class axis read / write / destructive (``09-AGENTIC-ADMIN.md`` §133).  Exactly
one classifier exists (RFP-CL-004) and the shipped MCP catalog is classified
**explicitly** — the terminal-verb heuristic below applies only to tools
registered outside the shipped catalog, and deployments can override any name
with :func:`register_tool_class`.
"""

from __future__ import annotations

from enum import StrEnum

__all__ = ["ToolClass", "classify_tool", "register_tool_class"]


class ToolClass(StrEnum):
    """Risk class of one MCP tool — the class guardrail policies match on."""

    READ = "read"
    WRITE = "write"
    DESTRUCTIVE = "destructive"
    DELETE = "delete"
    SECRETS = "secrets"


#: Explicit classification of every tool in the shipped MCP catalog
#: (``apps/mcp/tools_*.py`` ``@mcp_app.tool`` registrations).  Read tools are
#: enumerated just like the risky ones — nothing about the shipped catalog is
#: left to the heuristic.
_CATALOG: dict[str, ToolClass] = {
    # read — query/inspect surfaces
    "scrape.parse_pdf": ToolClass.READ,
    "scrape.ocr": ToolClass.READ,
    "scrape.transcribe": ToolClass.READ,
    "voyant.analyze": ToolClass.READ,
    "voyant.artifacts.list": ToolClass.READ,
    "voyant.discover": ToolClass.READ,
    "voyant.discovery.services.get": ToolClass.READ,
    "voyant.discovery.services.list": ToolClass.READ,
    "voyant.governance.schema": ToolClass.READ,
    "voyant.jobs.list": ToolClass.READ,
    "voyant.kpi": ToolClass.READ,
    "voyant.kpi_templates.categories": ToolClass.READ,
    "voyant.kpi_templates.get": ToolClass.READ,
    "voyant.kpi_templates.list": ToolClass.READ,
    "voyant.kpi_templates.render": ToolClass.READ,
    "voyant.lineage": ToolClass.READ,
    "voyant.ontology.interfaces.list": ToolClass.READ,
    "voyant.ontology.objects.get": ToolClass.READ,
    "voyant.ontology.objects.list": ToolClass.READ,
    "voyant.ontology.traverse": ToolClass.READ,
    "voyant.ontology.types.get": ToolClass.READ,
    "voyant.ontology.types.list": ToolClass.READ,
    "voyant.preset": ToolClass.READ,
    "voyant.presets.get": ToolClass.READ,
    "voyant.presets.list": ToolClass.READ,
    "voyant.profile": ToolClass.READ,
    "voyant.quality": ToolClass.READ,
    "voyant.quotas.limits": ToolClass.READ,
    "voyant.quotas.tiers": ToolClass.READ,
    "voyant.quotas.usage": ToolClass.READ,
    "voyant.scraper.ai.match": ToolClass.READ,
    "voyant.scraper.skill.list": ToolClass.READ,
    "voyant.scraper.task.status": ToolClass.READ,
    "voyant.scraper.template.list": ToolClass.READ,
    "voyant.scraper.templates.get": ToolClass.READ,
    "voyant.scraper.templates.list": ToolClass.READ,
    "voyant.scraper.templates.search": ToolClass.READ,
    "voyant.search": ToolClass.READ,
    "voyant.sources.get": ToolClass.READ,
    "voyant.sources.list": ToolClass.READ,
    "voyant.sql": ToolClass.READ,
    "voyant.status": ToolClass.READ,
    "voyant.tables.columns": ToolClass.READ,
    "voyant.tables.list": ToolClass.READ,
    "voyant.vector.search": ToolClass.READ,
    # write — create/update/execute surfaces
    "scrape.deep_archive": ToolClass.WRITE,
    "scrape.extract": ToolClass.WRITE,
    "scrape.fetch": ToolClass.WRITE,
    "voyant.artifact": ToolClass.WRITE,
    "voyant.discovery.scan": ToolClass.WRITE,
    "voyant.discovery.services.register": ToolClass.WRITE,
    "voyant.ingest": ToolClass.WRITE,
    "voyant.ontology.actions.execute": ToolClass.WRITE,
    "voyant.ontology.functions.run": ToolClass.WRITE,
    "voyant.ontology.links.create": ToolClass.WRITE,
    "voyant.ontology.objects.batch_create": ToolClass.WRITE,
    "voyant.ontology.objects.create": ToolClass.WRITE,
    "voyant.ontology.objects.update": ToolClass.WRITE,
    "voyant.ontology.types.create": ToolClass.WRITE,
    "voyant.quotas.set_tier": ToolClass.WRITE,
    "voyant.scraper.ai.generate": ToolClass.WRITE,
    "voyant.scraper.skill.execute": ToolClass.WRITE,
    "voyant.scraper.stream": ToolClass.WRITE,
    "voyant.scraper.task.create": ToolClass.WRITE,
    "voyant.scraper.task.run": ToolClass.WRITE,
    "voyant.scraper.template.run": ToolClass.WRITE,
    "voyant.scraper.templates.create": ToolClass.WRITE,
    "voyant.scraper.templates.export": ToolClass.WRITE,
    "voyant.scraper.templates.generate": ToolClass.WRITE,
    "voyant.scraper.templates.run": ToolClass.WRITE,
    "voyant.scraper.templates.validate": ToolClass.WRITE,
    "voyant.scraper.workflow.create": ToolClass.WRITE,
    "voyant.scraper.workflow.run": ToolClass.WRITE,
    "voyant.templates.execute": ToolClass.WRITE,
    "voyant.vector.index": ToolClass.WRITE,
    # destructive / delete / secrets
    "voyant.jobs.cancel": ToolClass.DESTRUCTIVE,
    "voyant.sources.delete": ToolClass.DELETE,
    "voyant.ontology.links.delete": ToolClass.DELETE,
    # connector binding is human-only credential handling (09 §6)
    "voyant.connect": ToolClass.SECRETS,
}

#: Terminal-verb heuristic for tools outside the shipped catalog.  Names not
#: covered classify as ``write`` — never silently ``read``.
_VERB_CLASSES: dict[str, ToolClass] = {
    "list": ToolClass.READ,
    "get": ToolClass.READ,
    "search": ToolClass.READ,
    "find": ToolClass.READ,
    "query": ToolClass.READ,
    "read": ToolClass.READ,
    "show": ToolClass.READ,
    "status": ToolClass.READ,
    "traverse": ToolClass.READ,
    "columns": ToolClass.READ,
    "schema": ToolClass.READ,
    "render": ToolClass.READ,
    "validate": ToolClass.READ,
    "profile": ToolClass.READ,
    "quality": ToolClass.READ,
    "analyze": ToolClass.READ,
    "create": ToolClass.WRITE,
    "update": ToolClass.WRITE,
    "run": ToolClass.WRITE,
    "execute": ToolClass.WRITE,
    "register": ToolClass.WRITE,
    "ingest": ToolClass.WRITE,
    "index": ToolClass.WRITE,
    "generate": ToolClass.WRITE,
    "export": ToolClass.WRITE,
    "import": ToolClass.WRITE,
    "connect": ToolClass.SECRETS,
    "delete": ToolClass.DELETE,
    "destroy": ToolClass.DESTRUCTIVE,
    "purge": ToolClass.DESTRUCTIVE,
    "reset": ToolClass.DESTRUCTIVE,
    "cancel": ToolClass.DESTRUCTIVE,
}

#: Deployment overrides (same plug-in contract as the evaluator/target
#: registries in ``apps.evals``).
_OVERRIDES: dict[str, ToolClass] = {}


def register_tool_class(tool_name: str, tool_class: ToolClass) -> None:
    """Override the risk class of one tool name (fail-loud on bad input)."""
    if not tool_name:
        raise ValueError("tool_name is required")
    if not isinstance(tool_class, ToolClass):
        raise ValueError(f"tool_class must be a ToolClass, got {type(tool_class).__name__}")
    _OVERRIDES[tool_name] = tool_class


def classify_tool(tool_name: str) -> ToolClass:
    """The ONE risk-class resolution for a tool name.

    Order: deployment override → shipped catalog → terminal-verb heuristic on
    the dotted name's last action word (``batch_create`` → ``create``) →
    ``write`` (conservative default).
    """
    override = _OVERRIDES.get(tool_name)
    if override is not None:
        return override
    catalogued = _CATALOG.get(tool_name)
    if catalogued is not None:
        return catalogued
    tail = tool_name.rsplit(".", 1)[-1]
    for word in reversed(tail.split("_")):
        verb_class = _VERB_CLASSES.get(word)
        if verb_class is not None:
            return verb_class
    return ToolClass.WRITE
