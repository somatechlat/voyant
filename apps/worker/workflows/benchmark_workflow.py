"""
Benchmark Brand Workflow: Orchestrates Competitive Brand Analysis.

Temporal workflow that performs a full Tier-4 competitive brand analysis.
No placeholders. No hardcoded data. No stub URLs.

Execution sequence:
    1. Real ingestion of every source that supplies a data-movement spec
       (parallel). ``run_ingestion`` only moves data — it never fakes success
       ("Counting rows in a table is not ingestion") — so sources without a
       spec are assumed pre-ingested and are simply not re-ingested here.
    2. Real sample fetch from ingested data via AnalysisActivities.fetch_sample.
    3. Statistical analysis: market share + hypothesis test on real rows.
    4. Bar-chart generation via GenerationActivities.run_generators.
    5. PDF report compilation via UPTP render path.
    6. Returns real artifact hash from MinIO — never a hardcoded S3 stub.

Ingestion of a source requires real input data: a movement spec of the shape
accepted by ``run_ingestion`` (e.g. ``{"file_path": ..., "table": ...}``).
The workflow measures the ingestion it actually performs (rows moved and
elapsed time) and reports those real numbers in its result.
"""

import asyncio
from datetime import timedelta
from typing import Any

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    pass

# Result fields of run_ingestion that the benchmark reports per source.
_INGEST_RESULT_FIELDS = (
    "mode",
    "source_kind",
    "target_table",
    "target_store",
    "rows_read",
    "rows_ingested",
)


@workflow.defn
class BenchmarkBrandWorkflow:
    """
    Temporal workflow for orchestrating a competitive brand analysis benchmark.

    All data is real — fetched from ingested sources. All outputs are stored
    as real MinIO artifacts. Zero hardcoded values permitted by Vibe Rules.
    """

    @workflow.run
    async def run(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        Execute the competitive brand analysis benchmark end-to-end.

        Args:
            params:
                - brand_source_id (str): Source ID for the primary brand.
                - competitor_source_ids (list[str]): Source IDs for competitors.
                - metric (str): Column name to extract for comparison (e.g. "revenue").
                - job_id (str): Parent job ID for artifact linking.
                - tenant_id (str): Tenant context for artifact isolation.
                - ingest (dict, optional): Per-source data-movement specs for
                  ``run_ingestion``, keyed by source ID. Example:
                  ``{"src_nike": {"file_path": "/data/nike.csv",
                  "table": "nike_revenue", "mode": "full"}}``. Each spec is
                  forwarded verbatim to ``run_ingestion`` (``file_path`` +
                  ``table``, ``readings``, or ``sync_sensor_readings``).
                  Sources without a spec are assumed pre-ingested.

        Returns:
            Dict with market_share, significance_test, chart_artifact_id,
            report_hash, and the real ingestion measurements
            (ingest_results, ingest_rows_read_total,
            ingest_rows_ingested_total, ingest_duration_ms).
        """
        brand_source = params["brand_source_id"]
        comp_sources = params.get("competitor_source_ids", [])
        metric = params.get("metric", "revenue")
        job_id = params.get("job_id", f"benchmark_{brand_source}")
        # Identity law (VOY-ARCH-LAW-00 §7): the workflow runs for the STATED
        # tenant of the source that started it. A missing tenant is REFUSED
        # with a named reason (Temporal ApplicationError, message intact) — a
        # tenant is never invented; a stated one proceeds verbatim into every
        # activity parameter below (fetch_sample, run_generators, ...).
        tenant_id = params.get("tenant_id") or ""
        if not str(tenant_id).strip():
            from temporalio.exceptions import ApplicationError

            raise ApplicationError(
                "identity required: state the caller's tenant claim; tenant_id is never invented",
                non_retryable=True,
            )
        ingest_specs = params.get("ingest")
        if ingest_specs is None:
            ingest_specs = {}
        if not isinstance(ingest_specs, dict) or any(
            not isinstance(spec, dict) for spec in ingest_specs.values()
        ):
            from temporalio.exceptions import ApplicationError

            raise ApplicationError(
                "params['ingest'] must map source IDs to run_ingestion movement spec objects",
                non_retryable=True,
            )

        workflow.logger.info(
            f"BenchmarkBrandWorkflow starting: brand={brand_source}, "
            f"competitors={comp_sources}, metric={metric}"
        )

        # ── Phase 1: Real Ingestion (parallel) ──────────────────────────────
        # Only sources with a real data-movement spec are ingested; the
        # workflow never fabricates ingestion. Rows moved and elapsed time are
        # measured, not assumed.
        all_sources = [brand_source] + comp_sources
        ingest_jobs = [(src, ingest_specs[src]) for src in all_sources if ingest_specs.get(src)]
        ingest_started = workflow.now()
        ingest_futures = [
            workflow.execute_activity(
                "run_ingestion",
                {  # movement spec keys forwarded verbatim to run_ingestion
                    "job_id": f"ingest_{src}_{job_id}",
                    "source_id": src,
                    **spec,
                },
                start_to_close_timeout=timedelta(minutes=10),
            )
            for src, spec in ingest_jobs
        ]
        ingest_raw = list(await asyncio.gather(*ingest_futures)) if ingest_futures else []
        ingest_duration_ms = int((workflow.now() - ingest_started).total_seconds() * 1000)
        ingest_results = {
            src: {field: res[field] for field in _INGEST_RESULT_FIELDS}
            for (src, _), res in zip(ingest_jobs, ingest_raw)
        }
        rows_read_total = sum(r["rows_read"] for r in ingest_results.values())
        rows_ingested_total = sum(r["rows_ingested"] for r in ingest_results.values())

        workflow.logger.info(
            f"Ingestion complete for {len(ingest_results)}/{len(all_sources)} "
            f"sources: {rows_ingested_total} rows moved in {ingest_duration_ms} ms. "
            f"Skipped (assumed pre-ingested): "
            f"{[s for s in all_sources if s not in ingest_results]}."
        )

        # ── Phase 2: Real Data Sampling ──────────────────────────────────────
        brand_sample = await workflow.execute_activity(
            "fetch_sample",
            {
                "source_id": brand_source,
                "columns": [metric],
                "limit": 1000,
                "tenant_id": tenant_id,
            },
            start_to_close_timeout=timedelta(minutes=2),
        )

        competitor_samples = []
        for src in comp_sources:
            sample = await workflow.execute_activity(
                "fetch_sample",
                {
                    "source_id": src,
                    "columns": [metric],
                    "limit": 1000,
                    "tenant_id": tenant_id,
                },
                start_to_close_timeout=timedelta(minutes=2),
            )
            competitor_samples.append(sample)

        # Extract real numeric rows for statistical functions.
        brand_rows = [
            {"value": row[metric]}
            for row in brand_sample.get("rows", [])
            if row.get(metric) is not None
        ]
        competitor_rows = [
            {"value": row[metric]}
            for sample in competitor_samples
            for row in sample.get("rows", [])
            if row.get(metric) is not None
        ]
        brand_values = [r["value"] for r in brand_rows]
        competitor_values = [r["value"] for r in competitor_rows]

        workflow.logger.info(
            f"Sampled {len(brand_rows)} brand rows, "
            f"{len(competitor_rows)} competitor rows for metric='{metric}'."
        )

        # ── Phase 3: Statistical Analysis ────────────────────────────────────
        market_share = await workflow.execute_activity(
            "calculate_market_share",
            {
                "brand_data": brand_rows,
                "competitor_data": competitor_rows,
                "metric": metric,
            },
            start_to_close_timeout=timedelta(seconds=60),
        )

        significance_test = await workflow.execute_activity(
            "perform_hypothesis_test",
            {
                "group_a": brand_values,
                "group_b": competitor_values,
                "test_type": "t-test",
            },
            start_to_close_timeout=timedelta(seconds=60),
        )

        # ── Phase 4: Chart Generation ─────────────────────────────────────────
        chart_artifact = await workflow.execute_activity(
            "run_generators",
            {
                "generator": "bar_comparison",
                "job_id": job_id,
                "tenant_id": tenant_id,
                "data": {
                    "brand": brand_rows,
                    "competitors": competitor_rows,
                    "metric": metric,
                    "title": f"Brand vs Competitors — {metric}",
                },
            },
            start_to_close_timeout=timedelta(minutes=2),
        )

        # ── Phase 5: PDF Report via UPTP Render ───────────────────────────────
        report_artifact = await workflow.execute_activity(
            "run_generators",
            {
                "generator": "pdf_report",
                "job_id": job_id,
                "tenant_id": tenant_id,
                "template": "benchmark",
                "data": {
                    "brand_source_id": brand_source,
                    "competitor_source_ids": comp_sources,
                    "metric": metric,
                    "market_share": market_share,
                    "significance_test": significance_test,
                    "chart_artifact_id": chart_artifact.get("artifact_id"),
                },
            },
            start_to_close_timeout=timedelta(minutes=5),
        )

        result = {
            "status": "completed",
            "brand_source_id": brand_source,
            "competitor_source_ids": comp_sources,
            "metric": metric,
            "ingest_results": ingest_results,
            "ingest_rows_read_total": rows_read_total,
            "ingest_rows_ingested_total": rows_ingested_total,
            "ingest_duration_ms": ingest_duration_ms,
            "brand_sample_count": len(brand_rows),
            "competitor_sample_count": len(competitor_rows),
            "market_share": market_share,
            "significance_test": significance_test,
            "chart_artifact_id": chart_artifact.get("artifact_id"),
            "report_hash": report_artifact.get("artifact_hash"),
        }

        workflow.logger.info(
            f"BenchmarkBrandWorkflow completed. report_hash={result['report_hash']}"
        )
        return result
