"""Optional, local-only DuckDB profiling for bounded tabular datasets.

No SQL is accepted from the model or user. File access is limited to the
single path validated by LunaDataAnalyzer, and the database connection is
locked down before aggregate expressions are evaluated.
"""
from __future__ import annotations

import math
import tempfile
from pathlib import Path
from typing import Any

from luna_data_analysis import DataAnalysisError, LunaDataAnalyzer


class LunaDuckDBAnalyzer:
    """Read-only aggregate profiler backed by the optional DuckDB Python wheel."""

    MAX_FILE_BYTES = 256 * 1024 * 1024
    MAX_COLUMNS = 100
    MAX_HEADER_CHARS = 120
    MEMORY_LIMIT = "512MB"
    MAX_TEMP_DIRECTORY_SIZE = "512MB"
    THREADS = 2
    SUPPORTED_SUFFIXES = (".csv", ".parquet", ".json", ".jsonl", ".ndjson")
    NUMERIC_TYPES = (
        "TINYINT", "SMALLINT", "INTEGER", "BIGINT", "HUGEINT",
        "UTINYINT", "USMALLINT", "UINTEGER", "UBIGINT", "UHUGEINT",
        "FLOAT", "REAL", "DOUBLE", "DECIMAL",
    )

    def __init__(self, file_guard: LunaDataAnalyzer):
        self.file_guard = file_guard

    @staticmethod
    def _quote_identifier(value: str) -> str:
        """Quote a DuckDB identifier; never treat a column label as SQL."""
        return '"' + str(value).replace('"', '""') + '"'

    @staticmethod
    def _quote_literal(value: str) -> str:
        """Quote one SQL string literal used only for an allow-listed path."""
        return "'" + str(value).replace("'", "''") + "'"

    @staticmethod
    def _safe_number(value: Any) -> int | float | None:
        if value is None:
            return None
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, int):
            return value
        try:
            number = float(value)
        except (TypeError, ValueError, OverflowError):
            return None
        if not math.isfinite(number):
            return None
        return round(number, 6)

    @classmethod
    def _is_numeric(cls, type_name: str) -> bool:
        normalized = str(type_name or "").upper().strip()
        return any(
            normalized == marker or normalized.startswith(marker + "(")
            for marker in cls.NUMERIC_TYPES
        )

    @staticmethod
    def _supports_distinct(type_name: str) -> bool:
        normalized = str(type_name or "").upper()
        return not any(
            marker in normalized
            for marker in ("LIST", "STRUCT", "MAP(", "UNION(", "[]", "JSON")
        )

    def profile_dataset(self, file_path: str | Path) -> dict[str, Any]:
        """Read one allow-listed local file and return aggregate statistics only."""
        path = self.file_guard.resolve_local_dataset(
            file_path, max_file_bytes=self.MAX_FILE_BYTES
        )
        suffix = path.suffix.casefold()
        if suffix not in self.SUPPORTED_SUFFIXES:
            raise DataAnalysisError("صيغة الملف غير مدعومة للتحليل الجدولي.")

        try:
            import duckdb
        except Exception:
            raise DataAnalysisError(
                "محرك DuckDB الاختياري غير مثبت. ثبّت متطلبات التحليل الاختيارية."
            ) from None

        connection = None
        try:
            with tempfile.TemporaryDirectory(prefix="veio-duckdb-") as temp_dir:
                connection = duckdb.connect(
                    database=":memory:",
                    config={
                        "threads": str(self.THREADS),
                        "memory_limit": self.MEMORY_LIMIT,
                        "temp_directory": temp_dir,
                        "max_temp_directory_size": self.MAX_TEMP_DIRECTORY_SIZE,
                        "autoinstall_known_extensions": "false",
                        "autoload_known_extensions": "true",
                        "allow_community_extensions": "false",
                        "allow_extension_repositories": "forbidden",
                        "allow_persistent_secrets": "false",
                        "allow_unsigned_extensions": "false",
                    },
                )

                # Restrict DuckDB to this exact source file and its private spill
                # directory before disabling all other external file access.
                source_literal = self._quote_literal(path.as_posix())
                spill_literal = self._quote_literal(Path(temp_dir).as_posix())
                connection.execute(f"SET allowed_paths = [{source_literal}]")
                connection.execute(f"SET allowed_directories = [{spill_literal}]")

                # Load only packaged core readers, with automatic installation
                # disabled. Missing offline extensions fail closed.
                if suffix == ".parquet":
                    connection.execute("LOAD parquet")
                elif suffix in {".json", ".jsonl", ".ndjson"}:
                    connection.execute("LOAD json")

                connection.execute("SET enable_external_access = false")
                connection.execute("SET lock_configuration = true")

                try:
                    if suffix == ".csv":
                        relation = connection.read_csv(str(path))
                    elif suffix == ".parquet":
                        relation = connection.read_parquet(str(path))
                    elif suffix in {".jsonl", ".ndjson"}:
                        relation = connection.read_json(
                            str(path), format="newline_delimited"
                        )
                    else:
                        relation = connection.read_json(str(path))

                    raw_names = [str(name) for name in relation.columns]
                    types = [str(value) for value in relation.types]
                    if not raw_names:
                        raise DataAnalysisError("الملف لا يحتوي على أعمدة قابلة للتحليل.")
                    if len(raw_names) > self.MAX_COLUMNS:
                        raise DataAnalysisError(
                            f"عدد الأعمدة يتجاوز الحد الآمن ({self.MAX_COLUMNS})."
                        )
                    if len(types) != len(raw_names):
                        raise DataAnalysisError("تعذر قراءة مخطط أعمدة الملف.")
                    if any(not name or len(name) > self.MAX_HEADER_CHARS for name in raw_names):
                        raise DataAnalysisError(
                            f"عناوين الأعمدة الفارغة أو الأطول من {self.MAX_HEADER_CHARS} حرفًا غير مدعومة."
                        )
                    if len({name.casefold() for name in raw_names}) != len(raw_names):
                        raise DataAnalysisError("عناوين الأعمدة المكررة غير مدعومة.")

                    expressions = ["count(*) AS _veio_rows"]
                    column_offsets: list[dict[str, Any]] = []
                    offset = 1
                    for index, (name, type_name) in enumerate(zip(raw_names, types)):
                        quoted = self._quote_identifier(name)
                        distinct_supported = self._supports_distinct(type_name)
                        expressions.append(f"count({quoted}) AS _veio_nonempty_{index}")
                        nonempty_offset = offset
                        offset += 1
                        distinct_offset = None
                        if distinct_supported:
                            expressions.append(f"count(DISTINCT {quoted}) AS _veio_distinct_{index}")
                            distinct_offset = offset
                            offset += 1
                        numeric_offsets = None
                        if self._is_numeric(type_name):
                            expressions.extend((
                                f"min({quoted}) AS _veio_min_{index}",
                                f"max({quoted}) AS _veio_max_{index}",
                                f"avg({quoted}) AS _veio_mean_{index}",
                            ))
                            numeric_offsets = (offset, offset + 1, offset + 2)
                            offset += 3
                        column_offsets.append({
                            "nonempty": nonempty_offset,
                            "distinct": distinct_offset,
                            "numeric": numeric_offsets,
                        })

                    aggregate_rows = (
                        relation.aggregate(", ".join(expressions))
                        .limit(1)
                        .fetchall()
                    )
                    aggregate = aggregate_rows[0] if aggregate_rows else None
                    if aggregate is None:
                        raise DataAnalysisError("تعذر الحصول على ملخص الملف.")
                    row_count = int(aggregate[0] or 0)

                    columns_profile = []
                    for name, type_name, positions in zip(raw_names, types, column_offsets):
                        nonempty = int(aggregate[positions["nonempty"]] or 0)
                        distinct_offset = positions["distinct"]
                        numeric_offsets = positions["numeric"]
                        column = {
                            "name": name,
                            "type": type_name[:80],
                            "non_empty": nonempty,
                            "missing": max(0, row_count - nonempty),
                            "distinct": (
                                int(aggregate[distinct_offset] or 0)
                                if distinct_offset is not None else None
                            ),
                        }
                        if numeric_offsets is not None:
                            minimum, maximum, mean = (
                                aggregate[numeric_offsets[0]],
                                aggregate[numeric_offsets[1]],
                                aggregate[numeric_offsets[2]],
                            )
                            column["statistics"] = {
                                "min": self._safe_number(minimum),
                                "max": self._safe_number(maximum),
                                "mean": self._safe_number(mean),
                            }
                        columns_profile.append(column)

                    version = str(getattr(duckdb, "__version__", "unknown"))
                    return {
                        "engine": f"DuckDB {version}",
                        "file": path.name,
                        "format": suffix.lstrip("."),
                        "rows_analyzed": row_count,
                        "columns": len(raw_names),
                        "columns_profile": columns_profile,
                        "privacy": (
                            "Local file only; aggregate statistics and column metadata only. "
                            "No source rows or category values are returned."
                        ),
                        "limits": {
                            "max_file_bytes": self.MAX_FILE_BYTES,
                            "memory_limit": self.MEMORY_LIMIT,
                            "max_temp_directory_size": self.MAX_TEMP_DIRECTORY_SIZE,
                            "threads": self.THREADS,
                        },
                    }
                finally:
                    # Close before TemporaryDirectory cleanup (required on Windows).
                    connection.close()
                    connection = None
        except DataAnalysisError:
            raise
        except Exception as exc:
            raise DataAnalysisError(
                f"تعذر تحليل الملف باستخدام DuckDB ({type(exc).__name__})."
            ) from None
        finally:
            if connection is not None:
                try:
                    connection.close()
                except Exception:
                    pass
