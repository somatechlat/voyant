"""File-to-DuckDB ingestion (CSV, JSON, Parquet, Excel)."""

import logging
import os
import re
from typing import Any

import duckdb
import pandas as pd

from apps.core.lib.errors import IngestionError

logger = logging.getLogger(__name__)

_SAFE_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_VALID_MODES = ("append", "replace")

# DuckDB reader functions per supported extension.
_READER_FUNCTIONS = {
    ".csv": "read_csv_auto",
    ".json": "read_json_auto",
    ".parquet": "read_parquet",
}


def _escape_sql_literal(value: str) -> str:
    """Escape a Python string for use inside a single-quoted SQL literal."""
    return value.replace("'", "''")


class DirectFileIngester:
    """
    A utility class designed to ingest structured data files directly into a DuckDB database.

    This ingester supports various common file formats and loads data into
    specified tables within the DuckDB instance. If the target table does not
    exist it is created; if it exists, new rows are appended (``mode="append"``)
    or the table is rebuilt from the file (``mode="replace"``).

    The returned ``rows`` value is the number of rows actually written to the
    table by this call — not the total number of rows in the table.
    """

    def __init__(self, db_path: str = ":memory:"):
        """
        Initializes the DirectFileIngester with a connection to a DuckDB database.

        Args:
            db_path (str, optional): The path to the DuckDB database file. If ":memory:",
                                     an in-memory database will be used. Defaults to ":memory:".
        """
        self.conn = duckdb.connect(db_path)

    def _table_row_count(self, table_name: str) -> int | None:
        """Return the row count of an existing table, or None if it does not exist."""
        try:
            result = self.conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()
            return int(result[0]) if result else 0
        except duckdb.Error:
            return None

    def ingest_file(self, file_path: str, table_name: str, mode: str = "append") -> dict[str, Any]:
        """
        Ingests a data file into a specified DuckDB table.

        The file format is automatically detected based on its
        extension (CSV, JSON, Parquet, Excel).
        If the table does not exist, it will be created. Data is loaded using DuckDB's
        native `read_*_auto` functions or Pandas for Excel.

        Args:
            file_path (str): The full path to the data file to ingest.
            table_name (str): The name of the table in DuckDB where the data will be loaded.
            mode (str): "append" adds the file's rows to an existing table;
                        "replace" rebuilds the table from the file. Defaults to "append".

        Returns:
            Dict[str, Any]: A dictionary containing the ingestion status,
                            the target table name, the number of rows written by
                            this call, the resulting total row count of the table,
                            and the source file path.

        Raises:
            IngestionError: If the file is not found, the extension is unsupported,
                            the table name or mode is invalid, or an error occurs
                            during the ingestion process.
        """
        if not os.path.exists(file_path):
            raise IngestionError(
                "VYNT-8001", f"File not found: {file_path}", file_path=file_path
            )

        if not _SAFE_IDENTIFIER.match(table_name):
            raise IngestionError(
                "VYNT-8004",
                f"Invalid DuckDB table name: {table_name!r}",
                table=table_name,
            )

        if mode not in _VALID_MODES:
            raise IngestionError(
                "VYNT-8005",
                f"Unsupported ingest mode: {mode!r}. Supported modes: {', '.join(_VALID_MODES)}.",
                mode=mode,
            )

        _, ext = os.path.splitext(file_path)
        ext = ext.lower()

        try:
            if ext in _READER_FUNCTIONS:
                source_sql = f"{_READER_FUNCTIONS[ext]}('{_escape_sql_literal(file_path)}')"
            elif ext in (".xlsx", ".xls"):
                # For Excel files, use pandas for parsing, then load into DuckDB.
                # DuckDB's replacement scan resolves the local DataFrame `df`.
                df = pd.read_excel(file_path)  # noqa: F841
                source_sql = "df"
            else:
                raise IngestionError(
                    "VYNT-8002",
                    f"Unsupported file extension: {ext}."
                    " Supported types: CSV, JSON, Parquet, XLSX, XLS.",
                    format=ext,
                )

            rows_before = self._table_row_count(table_name)
            table_existed = rows_before is not None and mode != "replace"

            if not table_existed:
                self.conn.execute(f"DROP TABLE IF EXISTS {table_name}")
                self.conn.execute(
                    f"CREATE TABLE {table_name} AS SELECT * FROM {source_sql}"
                )
            else:
                self.conn.execute(
                    f"INSERT INTO {table_name} SELECT * FROM {source_sql}"
                )

            # Report rows actually written by this call and the table total.
            rows_total = self._table_row_count(table_name)
            if rows_total is None:
                raise IngestionError(
                    "VYNT-8003",
                    f"Target table {table_name} missing after ingestion",
                    table=table_name,
                )
            baseline = rows_before if table_existed else 0
            rows_written = rows_total - baseline

            logger.info(
                f"Ingested {rows_written} rows from {file_path} into table "
                f"{table_name} (mode={mode}, table_rows_total={rows_total})."
            )
            return {
                "status": "success",
                "table": table_name,
                "rows": rows_written,
                "rows_total": rows_total,
                "mode": mode,
                "source": file_path,
            }

        except IngestionError:
            raise
        except Exception as e:
            logger.error(
                f"Failed to ingest file '{file_path}' into table '{table_name}': {e}"
            )
            raise IngestionError(
                "VYNT-8003", f"Direct ingestion failed for {file_path}: {e}"
            ) from e
