"""
Ingestion Activities

Temporal activities for data ingestion.
"""

import asyncio
import logging
from datetime import UTC, datetime
from typing import Any

from temporalio import activity
from temporalio.exceptions import ApplicationError

from apps.core.config import get_settings
from apps.core.lib.circuit_breaker import CircuitBreakerOpenError
from apps.core.lib.contracts import get_contract, validate_schema
from apps.core.lib.errors import IngestionError
from apps.core.lib.retry_config import TIMEOUTS
from apps.governance.lib.lineage import get_lineage_graph
from apps.ingestion.lib.direct_utils import DirectFileIngester
from apps.ingestion.lib.readings_analytics import (
    SENSOR_READINGS_TABLE,
    sync_sensor_readings,
)
from apps.ingestion.lib.sensor_store import (
    SensorStoreUnavailable,
    push_readings,
)

logger = logging.getLogger(__name__)


class IngestActivities:
    """Activities for data ingestion, contract validation, and lineage recording."""

    def __init__(self):
        self.settings = get_settings()

    @activity.defn(name="run_ingestion")
    async def run_ingestion(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        Execute a data ingestion job that actually moves data.

        Exactly one data-movement spec must be present in ``params``:

        - ``file_path`` (with ``table``): load a CSV/JSON/Parquet/Excel file into
          the DuckDB analytics store via ``DirectFileIngester``. ``mode="full"``
          replaces the target table with the file contents; ``mode="incremental"``
          appends the file's rows to the existing table.
        - ``readings``: persist sensor readings into the sensors store via
          ``store_reading`` (``apps.sensors``). Each entry:
          ``{"sensor_external_id", "ts", "values": {metric: value},
          "quality"?: "ok"|"suspect"|"bad", "source_ip"?}``. One
          ``SensorReading`` row is written per metric point.
        - ``sync_sensor_readings``: export ``SensorReading`` rows from Postgres
          into the DuckDB ``sensor_readings`` analytics table (idempotent).
          Value: ``{"since"?, "until"?, "sensor_external_ids"?}`` (ISO-8601
          bounds). With ``mode="incremental"`` and no ``since``, the export
          resumes from the max ``ts`` already exported.

        Params:
            job_id: unique job identifier
            source_id: provenance label for the ingestion source
            mode: "full" or "incremental"
            tables: list of target tables (optional, reporting only)

        Returns real row counts written by the data movement — never table
        counts. A request without a data-movement spec fails with a non-retryable
        error: counting rows is not ingestion.
        """
        job_id = params.get("job_id")
        source_id = params.get("source_id")
        mode = params.get("mode", "full")
        tables = params.get("tables")

        activity.logger.info(
            f"Starting ingestion activity for job {job_id}, source {source_id}"
        )

        if mode not in ("full", "incremental"):
            raise ApplicationError(
                f"Unsupported ingestion mode: {mode}",
                non_retryable=True,
            )

        specs = {
            "file": params.get("file_path") is not None,
            "sensor_readings": params.get("readings") is not None,
            "readings_export": params.get("sync_sensor_readings") is not None,
        }
        if sum(specs.values()) != 1:
            raise ApplicationError(
                "run_ingestion requires exactly one data-movement spec: "
                "'file_path' (+ 'table'), 'readings', or 'sync_sensor_readings'. "
                "Counting rows in a table is not ingestion.",
                non_retryable=True,
            )

        rows_read = 0
        rows_written = 0
        detail: dict[str, Any] = {}

        try:
            if specs["file"]:
                source_kind = "file"
                file_path = params["file_path"]
                table = params.get("table") or (tables[0] if tables else None)
                if not table:
                    raise ApplicationError(
                        "file ingestion requires a target 'table'",
                        non_retryable=True,
                    )
                activity.heartbeat(f"Loading {file_path} into DuckDB table {table}")
                ingester = DirectFileIngester(db_path=self.settings.duckdb_path)
                try:
                    load = await asyncio.to_thread(
                        ingester.ingest_file,
                        file_path,
                        table,
                        mode="replace" if mode == "full" else "append",
                    )
                finally:
                    ingester.conn.close()
                target_table = load["table"]
                target_store = "duckdb"
                rows_read = load["rows"]
                rows_written = load["rows"]
                detail = {
                    "file": file_path,
                    "table_rows_total": load["rows_total"],
                    "load_mode": load["mode"],
                }

            elif specs["sensor_readings"]:
                source_kind = "sensor_readings"
                readings = params["readings"]
                if not isinstance(readings, list) or not readings:
                    raise ApplicationError(
                        "'readings' must be a non-empty list of reading payloads",
                        non_retryable=True,
                    )
                activity.heartbeat(f"Persisting {len(readings)} sensor readings")
                try:
                    # push_readings touches Django's synchronous ORM; Django
                    # forbids ORM calls on the event loop, so run it in a
                    # worker thread (same as a real Temporal worker must).
                    pushed = await asyncio.to_thread(push_readings, readings)
                except SensorStoreUnavailable as e:
                    raise ApplicationError(str(e), non_retryable=True) from e
                except (LookupError, ValueError, TypeError, KeyError) as e:
                    raise ApplicationError(
                        f"Invalid reading payload: {e}", non_retryable=True
                    ) from e
                target_table = "sensor_readings"
                target_store = "sensor_store"
                rows_read = pushed["readings_received"]
                rows_written = pushed["points_written"]
                detail = {
                    "readings_received": pushed["readings_received"],
                    "points_written": pushed["points_written"],
                    "note": "readings are appended as new points regardless of mode",
                }

            else:
                source_kind = "readings_export"
                export_params = params["sync_sensor_readings"]
                if export_params is None:
                    export_params = {}
                if not isinstance(export_params, dict):
                    raise ApplicationError(
                        "'sync_sensor_readings' must be an object",
                        non_retryable=True,
                    )
                since = export_params.get("since")
                until = export_params.get("until")
                if mode == "incremental" and since is None and until is None:
                    since = await asyncio.to_thread(self._duckdb_readings_watermark)
                activity.heartbeat("Exporting SensorReading rows to DuckDB")
                try:
                    # sync_sensor_readings reads the Django ORM (SensorReading)
                    # and writes DuckDB; run it off the event loop.
                    export = await asyncio.to_thread(
                        sync_sensor_readings,
                        db_path=self.settings.duckdb_path,
                        since=since,
                        until=until,
                        sensor_external_ids=export_params.get("sensor_external_ids"),
                    )
                except SensorStoreUnavailable as e:
                    raise ApplicationError(str(e), non_retryable=True) from e
                target_table = SENSOR_READINGS_TABLE
                target_store = "duckdb"
                rows_read = export["rows_read"]
                rows_written = export["rows_written"]
                detail = {
                    "rows_replaced": export["rows_replaced"],
                    "rows_appended": export["rows_appended"],
                    "table_rows_total": export["table_rows_total"],
                    "since": export["since"],
                    "until": export["until"],
                }

            result = {
                "job_id": job_id,
                "source_id": source_id,
                "status": "completed",
                "mode": mode,
                "source_kind": source_kind,
                "target_table": target_table,
                "target_store": target_store,
                "rows_read": rows_read,
                "rows_ingested": rows_written,
                "tables_synced": tables or [target_table],
                "completed_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
                "detail": detail,
            }

            activity.logger.info(
                f"Ingestion activity for job {job_id} completed: "
                f"{rows_written} rows written to {target_store}:{target_table}"
            )
            return result

        except ApplicationError:
            raise
        except IngestionError as e:
            raise ApplicationError(f"Ingestion failed: {e}", non_retryable=True) from e
        except CircuitBreakerOpenError:
            raise ApplicationError(
                "Ingestion service circuit breaker is open", non_retryable=True
            )
        except ValueError as e:
            raise ApplicationError(
                f"Invalid ingestion parameters: {e}", non_retryable=True
            )
        except Exception as e:
            activity.logger.error(f"Ingestion failed: {e}")
            raise

    def _duckdb_readings_watermark(self) -> str | None:
        """Return the max exported reading ``ts`` (ISO-8601) in DuckDB, or None."""
        import duckdb

        try:
            conn = duckdb.connect(database=self.settings.duckdb_path, read_only=True)
        except duckdb.Error:
            return None
        try:
            row = conn.execute(f"SELECT MAX(ts) FROM {SENSOR_READINGS_TABLE}").fetchone()
        except duckdb.Error:
            return None
        finally:
            conn.close()
        if not row or row[0] is None:
            return None
        return row[0].isoformat().replace("+00:00", "Z")

    @activity.defn(name="sync_airbyte")
    async def sync_airbyte(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        Trigger an Airbyte sync job with circuit breaker protection.

        Resolves the Airbyte connection ID from a UPTP generic URI if provided,
        triggers the sync, and optionally polls for completion.
        """
        from apps.ingestion.lib.airbyte_client import get_airbyte_client
        from apps.uptp_core.parser import URIParser

        connection_id = params.get("connection_id")
        generic_uri = params.get("generic_uri")
        tenant_id = params.get("tenant_id", "default")
        job_id = params.get("job_id")
        wait_for_completion = params.get("wait_for_completion", False)

        try:
            client = get_airbyte_client()

            # --- UPTP Generic URI Resolution ---
            if generic_uri:
                activity.heartbeat("Parsing UPTP generic URI configuration")
                activity.logger.info(
                    f"Deconstructing generic URI for tenant {tenant_id}"
                )

                parsed_source = URIParser.parse_uri(generic_uri)
                destination_namespace = f"tenant_{tenant_id}_iceberg"

                # Dynamic connection resolution via Voyant Airbyte Client
                connection_id = await client.create_dynamic_connection(  # type: ignore[attr-defined]
                    workspace_id=tenant_id,
                    connector_id=parsed_source["connector_id"],
                    credentials=parsed_source["config"],
                    target_namespace=destination_namespace,
                )

            if not connection_id:
                raise ApplicationError(
                    "connection_id or generic_uri is exclusively required",
                    non_retryable=True,
                )

            activity.logger.info(
                f"Triggering Airbyte sync for configured UPTP connection: {connection_id}"
            )

            # Trigger the sync
            activity.heartbeat("Triggering Airbyte sync")
            result = await client.trigger_sync(connection_id)

            airbyte_job_id = result.get("job_id")

            # Optionally wait for completion
            if wait_for_completion and airbyte_job_id:
                activity.heartbeat("Waiting for Airbyte sync completion")
                final_status = await client.wait_for_completion(
                    airbyte_job_id,
                    poll_interval=10.0,
                    timeout=TIMEOUTS["ingestion_airbyte"].total_seconds() - 60,
                )
                result.update(final_status)

            activity.logger.info(f"Airbyte sync complete: job_id={airbyte_job_id}")

            return {
                "job_id": job_id,
                "airbyte_job_id": airbyte_job_id,
                "connection_id": connection_id,
                "status": result.get("status", "triggered"),
                "records_synced": result.get("records_synced", 0),
                "bytes_synced": result.get("bytes_synced", 0),
            }

        except CircuitBreakerOpenError:
            activity.logger.error("Airbyte circuit breaker is OPEN")
            raise ApplicationError(
                "Airbyte service circuit breaker is open - service unavailable",
                non_retryable=True,
            )
        except TimeoutError as e:
            activity.logger.error(f"Airbyte sync timed out: {e}")
            raise ApplicationError(
                f"Airbyte sync timed out: {e}",
                non_retryable=False,  # Retry may succeed
            )
        except Exception as e:
            activity.logger.error(f"Airbyte sync failed: {e}")
            raise

    @activity.defn(name="connect_airbyte_source")
    async def connect_airbyte_source(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        Provision an Airbyte source and optionally a destination.

        This activity connects a new source to Airbyte by provisioning it via
        the Airbyte API. If destination parameters are provided, it also provisions
        a destination (e.g. DuckDB or Postgres) and creates a connection between
        source and destination.

        Params:
            source_id: Voyant source identifier
            workspace_id: Airbyte workspace / tenant ID
            source_definition_id: Airbyte source definition (connector) ID
            source_name: Human-readable name for the source
            connection_config: Source-specific configuration dict
            destination_definition_id: (optional) Airbyte destination definition ID
            destination_name: (optional) Human-readable destination name
            destination_config: (optional) Destination-specific configuration dict
        """
        from apps.ingestion.lib.airbyte_client import get_airbyte_client

        source_id = params.get("source_id")
        workspace_id = params.get("workspace_id", "default")
        source_definition_id = params.get("source_definition_id")
        source_name = params.get("source_name", f"source-{source_id}")
        connection_config = params.get("connection_config", {})
        destination_definition_id = params.get("destination_definition_id")
        destination_name = params.get("destination_name")
        destination_config = params.get("destination_config", {})

        if not source_definition_id:
            raise ApplicationError(
                "source_definition_id is required for Airbyte source provisioning",
                non_retryable=True,
            )

        try:
            client = get_airbyte_client()

            # Step 1: Provision the source
            activity.heartbeat("Provisioning Airbyte source")
            source_result = await client.connect_source(
                workspace_id=workspace_id,
                source_definition_id=source_definition_id,
                name=source_name,
                connection_config=connection_config,
            )

            airbyte_source_id = source_result.get("source_id")
            activity.logger.info(f"Airbyte source provisioned: {airbyte_source_id}")

            result: dict[str, Any] = {
                "source_id": source_id,
                "airbyte_source_id": airbyte_source_id,
                "status": "connected",
            }

            # Step 2: Optionally provision a destination
            if destination_definition_id:
                activity.heartbeat("Provisioning Airbyte destination")
                dest_name = destination_name or f"dest-{source_id}"
                dest_result = await client.provision_destination(
                    workspace_id=workspace_id,
                    destination_definition_id=destination_definition_id,
                    name=dest_name,
                    connection_config=destination_config,
                )
                airbyte_dest_id = dest_result.get("destination_id")
                activity.logger.info(
                    f"Airbyte destination provisioned: {airbyte_dest_id}"
                )
                result["airbyte_destination_id"] = airbyte_dest_id
                result["destination_status"] = "provisioned"

            return result

        except CircuitBreakerOpenError:
            activity.logger.error("Airbyte circuit breaker is OPEN")
            raise ApplicationError(
                "Airbyte service circuit breaker is open - service unavailable",
                non_retryable=True,
            )
        except Exception as e:
            activity.logger.error(f"Airbyte source connection failed: {e}")
            raise

    @activity.defn(name="validate_contract_activity")
    async def validate_contract_activity(
        self, params: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Validate the data contract for the given source before ingestion.

        Checks whether a contract is registered for the source, then validates
        the supplied sample_data against the contract schema using validate_schema.
        Returns skipped=True if no contract exists for the source.
        """
        source_id = params.get("source_id")

        # Check if a contract is registered for this source and return its status.
        contract = get_contract(source_id) if source_id else None

        if not contract:
            activity.logger.info(
                f"No contract found for {source_id}, skipping validation"
            )
            return {"valid": True, "skipped": True}

        activity.logger.info(f"Validating contract for {source_id} v{contract.version}")

        # Validate data schema
        # In this phase, we act on the manifest or connection test
        validation_result = validate_schema(contract, params.get("sample_data", []))

        return {
            "valid": validation_result.valid,
            "contract_version": contract.version,
            "error_count": len(validation_result.errors),
            "errors": validation_result.errors,
        }

    @activity.defn(name="record_lineage_activity")
    async def record_lineage_activity(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        Record data lineage edges for the ingestion job.

        Links the ingested source to the output table node in the lineage graph.
        """
        job_id = params.get("job_id")
        source_id = params.get("source_id")
        tenant_id = params.get("tenant_id", "default")

        graph = get_lineage_graph()

        # Link Source -> Job -> Table
        # Here 'table' is the ingested output
        output_table = f"raw_{source_id}"

        graph.record_job_lineage(
            job_id=job_id or "",
            tenant_id=tenant_id,
            source_tables=[f"source:{source_id}"],
            output_artifacts=[f"table:{output_table}"],
        )

        activity.logger.info(f"Recorded lineage for job {job_id}")
        return {"recorded": True, "nodes": 3}
