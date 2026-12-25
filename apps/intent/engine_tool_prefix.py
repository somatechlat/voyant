"""Prefix-based tool handlers (ontology, discovery, quotas, presets, scrape, ...)."""

from __future__ import annotations

from apps.intent.engine_tool_handlers import _handle_search

#: Source-stated actor for system-initiated dispatches from the intent engine
#: (VOY-ARCH-LAW-00 — the sink never invents an actor; cf. the repo's
#: ``system:scheduler-runner`` / ``system:activation-service`` receipt pattern).
SYSTEM_ACTOR = "system:intent-engine"

# ── Prefix-based handlers ──────────────────────────────────────────────────


def _handle_ontology(tool: str, params: dict, tenant_id: str) -> dict:
    from apps.ontology.services import (
        LinkService,
        ObjectService,
        ObjectTypeService,
    )

    if tool == "voyant.ontology.types.list":
        types = ObjectTypeService.list(tenant_id)
        return {
            "types": [
                {"id": str(t.id), "name": t.name, "description": t.description} for t in types
            ]
        }

    if tool == "voyant.ontology.types.get":
        ot = ObjectTypeService.get(tenant_id, params.get("type_id", ""))
        return {
            "id": str(ot.id),
            "name": ot.name,
            "description": ot.description,
            "version": ot.version,
        }

    if tool == "voyant.ontology.types.create":
        ot = ObjectTypeService.create(
            tenant_id,
            name=params.get("name", ""),
            description=params.get("description", ""),
            properties=params.get("properties", []),
        )
        return {"id": str(ot.id), "name": ot.name}

    if tool == "voyant.ontology.objects.list":
        objs = ObjectService.list(tenant_id, object_type_id=params.get("type_id"))
        return {
            "objects": [
                {
                    "id": str(o.id),
                    "properties": o.properties,
                    "type": o.object_type.name,
                }
                for o in objs[: params.get("limit", 100)]
            ]
        }

    if tool == "voyant.ontology.objects.create":
        obj = ObjectService.create(
            tenant_id,
            params.get("type_id", ""),
            params.get("properties", {}),
        )
        return {"id": str(obj.id), "properties": obj.properties}

    if tool == "voyant.ontology.objects.get":
        obj = ObjectService.get(tenant_id, params.get("object_id", ""))
        return {
            "id": str(obj.id),
            "properties": obj.properties,
            "type": obj.object_type.name,
        }

    if tool == "voyant.ontology.objects.update":
        obj = ObjectService.update(
            tenant_id,
            params.get("object_id", ""),
            params.get("properties", {}),
        )
        return {"id": str(obj.id), "version": obj.version}

    if tool == "voyant.ontology.objects.batch_create":
        objects = ObjectService.batch_create(
            tenant_id,
            params.get("type_id", ""),
            params.get("items", []),
        )
        return {"created": len(objects)}

    if tool == "voyant.ontology.links.create":
        link = LinkService.create(
            tenant_id,
            params.get("link_type_id", ""),
            params.get("source_object_id", ""),
            params.get("target_object_id", ""),
            params.get("properties"),
        )
        return {"id": str(link.id)}

    if tool == "voyant.ontology.links.delete":
        LinkService.delete(tenant_id, params.get("link_id", ""))
        return {"status": "deleted"}

    if tool == "voyant.ontology.traverse":
        results = LinkService.traverse(
            tenant_id,
            params.get("object_id", ""),
            link_type_name=params.get("link_type_name"),
            direction=params.get("direction", "outgoing"),
            max_depth=min(params.get("max_depth", 1), 10),
        )
        return {"results": results, "count": len(results)}

    if tool == "voyant.ontology.interfaces.list":
        from apps.ontology.models import Interface

        ifaces = Interface.objects.filter(tenant_id=tenant_id, deleted_at__isnull=True)
        return {"interfaces": [{"id": str(i.id), "name": i.name} for i in ifaces]}

    if tool == "voyant.ontology.actions.execute":
        from apps.ontology.action_executor import ActionExecutor

        executor = ActionExecutor()
        result = executor.execute(
            tenant_id,
            params.get("action_type_id", ""),
            params.get("object_id", ""),
            params.get("params", {}),
            # VOY-ARCH-LAW-00: the intent engine is a genuinely system-initiated
            # dispatch — its actor is stated at the SOURCE (the repo's
            # system-actor receipt pattern, cf. "system:scheduler-runner") and
            # never invented at a sink.
            actor=SYSTEM_ACTOR,
        )
        return {
            "success": result.success,
            "changes": result.changes,
            "errors": result.errors,
        }

    if tool == "voyant.ontology.functions.run":
        from apps.ontology.function_runner import FunctionRunner

        runner = FunctionRunner()
        result = runner.run(
            tenant_id,
            params.get("function_id", ""),
            params.get("input_data", {}),
        )
        return {
            "success": result.success,
            "output": result.output,
            "duration_ms": result.duration_ms,
        }

    return {"error": f"Unknown ontology tool: {tool}"}


def _handle_discovery(tool: str, params: dict, tenant_id: str) -> dict:
    from apps.discovery.lib.catalog import get_catalog  # type: ignore[attr-defined]

    catalog = get_catalog()

    if tool == "voyant.discovery.services.list":
        services = catalog.list_services(tag=params.get("tag"))
        return {"services": [{"name": s.name, "base_url": s.base_url} for s in services]}

    if tool == "voyant.discovery.services.get":
        svc = catalog.get(params.get("name", ""))
        if not svc:
            return {"error": "Service not found"}
        return {"name": svc.name, "base_url": svc.base_url, "version": svc.version}

    if tool == "voyant.discovery.services.register":
        svc = catalog.register(
            name=params.get("name", ""),
            base_url=params.get("base_url", ""),
            spec_url=params.get("spec_url"),
            version=params.get("version", "1.0.0"),
        )
        return {"name": svc.name, "status": "registered"}

    if tool == "voyant.discovery.scan":
        from apps.discovery.lib.spec_parser import SpecParser

        parser = SpecParser()
        spec = parser.parse_from_url(params.get("url", ""))
        return {
            "title": spec.title,
            "version": spec.version,
            "endpoints": len(spec.endpoints),
        }

    return {"error": f"Unknown discovery tool: {tool}"}


def _handle_quotas(tool: str, params: dict, tenant_id: str) -> dict:
    from apps.core.lib.tenant_quotas import QuotaManager

    manager = QuotaManager()

    if tool == "voyant.quotas.tiers":
        return {"tiers": [t.value for t in manager.list_tiers()]}  # type: ignore[attr-defined]

    if tool == "voyant.quotas.usage":
        return manager.get_usage(tenant_id)  # type: ignore[attr-defined]

    if tool == "voyant.quotas.limits":
        return manager.get_limits(tenant_id)  # type: ignore[attr-defined]

    if tool == "voyant.quotas.set_tier":
        manager.set_tier(tenant_id, params.get("tier", "free"))  # type: ignore[attr-defined]
        return {"status": "updated", "tier": params.get("tier")}

    return {"error": f"Unknown quota tool: {tool}"}


def _handle_kpi_templates(tool: str, params: dict, tenant_id: str) -> dict:
    from apps.analysis.lib import kpi_templates

    if tool == "voyant.kpi_templates.list":
        templates = kpi_templates.list_templates(category=params.get("category"))
        return {"templates": [{"name": t["name"], "category": t["category"]} for t in templates]}

    if tool == "voyant.kpi_templates.get":
        template = kpi_templates.get_template(params.get("name", ""))
        if not template:
            return {"error": "Template not found"}
        return {
            "name": template.name,
            "category": template.category,
            "description": template.description,
            "sql": template.sql,
            "required_columns": template.required_columns,
            "optional_columns": template.optional_columns,
            "output_columns": template.output_columns,
        }

    if tool == "voyant.kpi_templates.render":
        sql = kpi_templates.render_template(params.get("name", ""), params.get("params", {}))
        return {"sql": sql}

    if tool == "voyant.kpi_templates.categories":
        return {"categories": kpi_templates.get_categories()}

    return {"error": f"Unknown KPI template tool: {tool}"}


def _handle_presets(tool: str, params: dict, tenant_id: str) -> dict:
    from apps.workflows.models import PresetJob

    if tool == "voyant.presets.list":
        presets = PresetJob.objects.filter(tenant_id=tenant_id).order_by("-created_at")[:20]
        return {
            "presets": [
                {"id": str(p.id), "name": p.preset_name, "status": p.status} for p in presets
            ]
        }

    if tool == "voyant.presets.get":
        preset = PresetJob.objects.filter(id=params.get("job_id", ""), tenant_id=tenant_id).first()
        if not preset:
            return {"error": "Preset not found"}
        return {
            "id": str(preset.id),
            "name": preset.preset_name,
            "status": preset.status,
            "parameters": preset.parameters,
        }

    return {"error": f"Unknown preset tool: {tool}"}


def _handle_vector(tool: str, params: dict, tenant_id: str) -> dict:
    if tool == "voyant.vector.search":
        return _handle_search(params, tenant_id)

    if tool == "voyant.vector.index":
        from apps.search.lib.embeddings import DenseEmbedder
        from apps.search.lib.milvus_store import get_vector_store

        store = get_vector_store()
        embedder = DenseEmbedder()
        text = params.get("text", "")
        result = embedder.embed(text)
        vec = result.embeddings[0]
        metadata = params.get("metadata", {})
        metadata["tenant_id"] = tenant_id
        metadata["text_preview"] = text[:1000]
        metadata["source_type"] = metadata.get("source_type", "api")
        store.add(id=params.get("item_id", ""), vector=vec, metadata=metadata)
        return {"status": "indexed", "text_length": len(text)}

    return {"error": f"Unknown vector tool: {tool}"}


def _handle_sources(tool: str, params: dict, tenant_id: str) -> dict:
    from apps.discovery.models import Source

    if tool == "voyant.sources.list":
        sources = Source.objects.filter(tenant_id=tenant_id)
        return {
            "sources": [
                {
                    "id": str(s.id),
                    "name": s.name,
                    "type": s.source_type,
                    "status": s.status,
                }
                for s in sources
            ]
        }

    if tool == "voyant.sources.get":
        source = Source.objects.filter(id=params.get("source_id", ""), tenant_id=tenant_id).first()
        if not source:
            return {"error": "Source not found"}
        return {
            "id": str(source.id),
            "name": source.name,
            "type": source.source_type,
            "config": source.connection_config,
        }

    if tool == "voyant.sources.delete":
        Source.objects.filter(id=params.get("source_id", ""), tenant_id=tenant_id).delete()
        return {"status": "deleted"}

    return {"error": f"Unknown sources tool: {tool}"}


def _handle_jobs(tool: str, params: dict, tenant_id: str) -> dict:
    from apps.workflows.models import Job

    if tool == "voyant.jobs.list":
        qs = Job.objects.filter(tenant_id=tenant_id)
        if params.get("status"):
            qs = qs.filter(status=params["status"])
        if params.get("job_type"):
            qs = qs.filter(job_type=params["job_type"])
        jobs = qs.order_by("-created_at")[: params.get("limit", 50)]
        return {
            "jobs": [{"id": str(j.job_id), "type": j.job_type, "status": j.status} for j in jobs]
        }

    if tool == "voyant.jobs.cancel":
        job = Job.objects.filter(job_id=params.get("job_id", ""), tenant_id=tenant_id).first()
        if not job:
            return {"error": "Job not found"}
        job.status = "cancelled"
        job.save(update_fields=["status"])
        return {"status": "cancelled", "job_id": str(job.job_id)}

    return {"error": f"Unknown jobs tool: {tool}"}


def _handle_artifacts(tool: str, params: dict, tenant_id: str) -> dict:
    from apps.workflows.models import Artifact

    if tool == "voyant.artifacts.list":
        arts = Artifact.objects.filter(job_id=params.get("job_id", ""))
        return {
            "artifacts": [
                {
                    "id": str(a.artifact_id),
                    "type": a.artifact_type,
                    "format": a.format,
                    "size": a.size_bytes,
                }
                for a in arts
            ]
        }

    return {"error": f"Unknown artifacts tool: {tool}"}


def _handle_tables(tool: str, params: dict, tenant_id: str) -> dict:
    from apps.core.lib.trino import get_trino_client

    client = get_trino_client()

    if tool == "voyant.tables.list":
        result = client.execute("SHOW TABLES", limit=100)
        return {"tables": [row[0] for row in result.rows]}

    if tool == "voyant.tables.columns":
        table = params.get("table", "")
        result = client.execute(f"DESCRIBE {table}", limit=100)
        return {"columns": [{"name": row[0], "type": row[1]} for row in result.rows]}

    return {"error": f"Unknown tables tool: {tool}"}


def _handle_governance(tool: str, params: dict, tenant_id: str) -> dict:
    if tool == "voyant.governance.schema":
        from apps.governance.lib.datahub import DataHubClient

        client = DataHubClient()
        schema = client.get_schema(params.get("urn", ""))  # type: ignore[attr-defined]
        return {"schema": schema}

    return {"error": f"Unknown governance tool: {tool}"}


def _handle_scrape(tool: str, params: dict, tenant_id: str) -> dict:
    if tool == "scrape.fetch":
        from apps.core.api_utils import run_async
        from apps.scraper.octopus.dispatcher import OctopusDispatcher
        from apps.scraper.octopus.schemas import OctopusARM, OctopusRequest

        engine = params.get("engine", "playwright")
        arm = {
            "httpx": OctopusARM.STATIC,
            "static": OctopusARM.STATIC,
            "playwright": OctopusARM.DYNAMIC,
            "dynamic": OctopusARM.DYNAMIC,
            "camoufox": OctopusARM.EVASION,
            "curl_cffi": OctopusARM.EVASION,
            "scrapy": OctopusARM.CRAWL,
        }.get(engine, OctopusARM.DYNAMIC)
        result = run_async(
            OctopusDispatcher().dispatch,
            OctopusRequest(
                url=params.get("url", ""),
                arm=arm,
                tenant_id=tenant_id,
                timeout_seconds=params.get("timeout", 30),
            ),
        )
        return {
            "status": "fetched" if result.success else "failed",
            "url": result.url,
            "status_code": result.status_code,
            "html_bytes": len(result.html or ""),
            "extracted_fields": result.extracted_fields,
            "error_code": result.error_code,
            "error_message": result.error_message,
        }

    if tool == "scrape.extract":
        from apps.scraper.parsing.html_parser import HTMLParser

        result = HTMLParser().extract(
            raw_html=params.get("html", ""),
            selectors=params.get("selectors", {}),
        )
        return {"data": result}

    if tool == "scrape.ocr":
        from apps.scraper.parsing.ocr_processor import OCRProcessor

        processor = OCRProcessor(language=params.get("language", "spa+eng"))
        return {"results": processor.batch_extract(params.get("images", []))}

    if tool == "scrape.parse_pdf":
        from apps.scraper.parsing.pdf_parser import PDFParser

        result = PDFParser().parse(
            pdf_path=params.get("pdf_url", ""),
            extract_tables=params.get("extract_tables", False),
        )
        return {"content": result}

    if tool == "scrape.transcribe":
        from apps.core.api_utils import run_async
        from apps.scraper.octopus.dispatcher import OctopusDispatcher
        from apps.scraper.octopus.schemas import OctopusARM, OctopusRequest

        results = []
        for media_url in params.get("media_urls", []):
            result = run_async(
                OctopusDispatcher().dispatch,
                OctopusRequest(
                    url=media_url,
                    arm=OctopusARM.TRANSCRIBE,
                    tenant_id=tenant_id,
                    language=params.get("language", "en"),
                    whisper_model=params.get("whisper_model", "base"),
                    transcription_format=params.get("format", "text"),
                ),
            )
            results.append(
                {
                    "url": result.url,
                    "success": result.success,
                    "transcription": result.transcription,
                    "transcription_language": result.transcription_language,
                    "segments": result.transcription_segments,
                    "error_code": result.error_code,
                    "error_message": result.error_message,
                }
            )
        return {"results": results}

    if tool == "scrape.deep_archive":
        from apps.core.api_utils import run_async
        from apps.scraper.octopus.dispatcher import OctopusDispatcher
        from apps.scraper.octopus.schemas import OctopusARM, OctopusRequest

        result = run_async(
            OctopusDispatcher().dispatch,
            OctopusRequest(
                url=params.get("url", ""),
                arm=OctopusARM.ARCHIVE,
                tenant_id=tenant_id,
                interaction_selectors=params.get("interaction_selectors", []),
                download_patterns=params.get("download_patterns", []),
                target_dir=params.get("target_dir", "scrapes/archive"),
                timeout_ms=params.get("timeout_ms", 60000),
            ),
        )
        return {
            "status": "archived" if result.success else "failed",
            "url": result.url,
            "artifact_uri": result.artifact_uri,
            "files_downloaded": result.files_downloaded,
            "interaction_states": list(result.interaction_states),
            "error_code": result.error_code,
            "error_message": result.error_message,
        }

    if tool == "voyant.scraper.template.run":
        from apps.scraper.template_api import execute_template

        return execute_template(
            params.get("template_id", ""),
            params.get("parameters", {}),
            tenant_id,
        )

    return {"error": f"Unknown scraper tool: {tool}"}
