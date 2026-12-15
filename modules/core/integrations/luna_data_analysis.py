"""Bounded, local-only CSV profiling for VEIO's data-science capability.

The analyzer uses Python's standard library, never executes formulas/macros,
never uploads rows, and returns aggregate statistics only. Reads are restricted
to the project folder and familiar user data folders; the caller still routes
this operation through VEIO's explicit privacy_read approval gate.
"""
from __future__ import annotations

import csv
import hashlib
import math
import statistics
from pathlib import Path
from typing import Any


class DataAnalysisError(ValueError):
    """A CSV input is unsupported, unsafe, or outside resource limits."""


class LunaDataAnalyzer:
    MAX_FILE_BYTES = 8 * 1024 * 1024
    MAX_ROWS = 10_000
    MAX_COLUMNS = 100
    MAX_HEADER_CHARS = 120
    MAX_DISTINCT = 10_000

    def __init__(self, project_root: str | Path, home: str | Path | None = None):
        self.project_root = Path(project_root).expanduser().resolve()
        self.home = Path(home or Path.home()).expanduser().resolve()
        self.allowed_roots = tuple(
            root for root in (
                self.project_root,
                self.home / "Desktop",
                self.home / "Downloads",
                self.home / "Documents",
                self.home / "Pictures",
            )
            if root.is_dir() and not root.is_symlink()
        )

    def _resolve_local_file(
        self,
        value: str | Path,
        *,
        allowed_suffixes: tuple[str, ...],
        max_file_bytes: int,
        path_message: str,
        format_message: str,
        size_message: str,
        reject_globs: bool = False,
    ) -> Path:
        raw = str(value or "").strip()
        if not raw or len(raw) > 1024:
            raise DataAnalysisError(path_message)
        candidate = Path(raw).expanduser()
        if candidate.is_symlink():
            raise DataAnalysisError("روابط الملفات الرمزية غير مسموح بها.")
        if reject_globs and any(char in str(candidate) for char in "*?[]{}"):
            raise DataAnalysisError("اسم الملف أو مساره يحتوي على رموز wildcard غير مدعومة.")
        try:
            resolved = candidate.resolve(strict=True)
        except (OSError, RuntimeError):
            raise DataAnalysisError("الملف غير موجود أو يتعذر الوصول إليه.") from None
        if not resolved.is_file():
            raise DataAnalysisError("المسار المحدد ليس ملفًا.")
        if resolved.suffix.casefold() not in allowed_suffixes:
            raise DataAnalysisError(format_message)
        if not any(resolved.is_relative_to(root) for root in self.allowed_roots):
            raise DataAnalysisError(
                "لخصوصية البيانات، التحليل مسموح داخل مجلد المشروع أو Desktop/Downloads/Documents/Pictures فقط."
            )
        try:
            if resolved.stat().st_size > max_file_bytes:
                raise DataAnalysisError(size_message)
        except OSError:
            raise DataAnalysisError("تعذر قراءة معلومات الملف.") from None
        return resolved

    def _resolve_input(self, value: str | Path) -> Path:
        return self._resolve_local_file(
            value,
            allowed_suffixes=(".csv",),
            max_file_bytes=self.MAX_FILE_BYTES,
            path_message="اكتب مسار ملف CSV صالحًا.",
            format_message="تحليل البيانات الحالي يقبل CSV فقط.",
            size_message="حجم CSV أكبر من 8 ميجابايت.",
        )

    def resolve_local_dataset(
        self, value: str | Path, *, max_file_bytes: int = 256 * 1024 * 1024
    ) -> Path:
        """Resolve exactly one allow-listed local tabular file; no globs or URLs."""
        return self._resolve_local_file(
            value,
            allowed_suffixes=(".csv", ".parquet", ".json", ".jsonl", ".ndjson"),
            max_file_bytes=max_file_bytes,
            path_message="اكتب مسار ملف بيانات محلي صالحًا.",
            format_message="تحليل DuckDB يقبل CSV أو Parquet أو JSON/JSONL/NDJSON فقط.",
            size_message="حجم الملف تجاوز الحد الآمن (256 ميجابايت).",
            reject_globs=True,
        )

    @staticmethod
    def _cell_number(value: Any) -> float | None:
        raw = str(value or "").strip()
        if not raw:
            return None
        normalized = raw.translate(str.maketrans(
            "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
            "01234567890123456789",
        ))
        normalized = normalized.replace("٬", "").replace("٫", ".")
        if normalized.startswith("(") and normalized.endswith(")"):
            normalized = "-" + normalized[1:-1]
        try:
            number = float(normalized)
        except (TypeError, ValueError, OverflowError):
            return None
        return number if math.isfinite(number) else None

    @staticmethod
    def _digest_row(row: list[str]) -> str:
        payload = "\x1f".join(str(value or "") for value in row)
        return hashlib.sha256(payload.encode("utf-8", errors="replace")).hexdigest()

    def _read_csv(self, file_path: str | Path, max_rows: int = 5_000):
        """قراءة CSV مشتركة: أعمدة نصية + صف العناوين + إحصاء التكرار — تُستخدم
        من analyze_csv ومن الارتباطات والتوزيعات ومقارنات المجموعات."""
        path = self._resolve_input(file_path)
        try:
            limit = max(1, min(int(max_rows), self.MAX_ROWS))
        except (TypeError, ValueError, OverflowError):
            raise DataAnalysisError("حد الصفوف غير صالح.") from None

        try:
            with path.open("r", encoding="utf-8-sig", newline="") as stream:
                sample = stream.read(8192)
                stream.seek(0)
                try:
                    dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
                except csv.Error:
                    dialect = csv.excel
                reader = csv.reader(stream, dialect)
                header = next(reader, None)
                if not header:
                    raise DataAnalysisError("ملف CSV فارغ أو بلا عناوين أعمدة.")
                if len(header) > self.MAX_COLUMNS:
                    raise DataAnalysisError("عدد الأعمدة يتجاوز الحد الآمن (100).")
                names = [str(item or "").strip()[:self.MAX_HEADER_CHARS] for item in header]
                if any(not name for name in names):
                    raise DataAnalysisError("كل أعمدة CSV لازم يكون لها عنوان.")
                if len({name.casefold() for name in names}) != len(names):
                    raise DataAnalysisError("عناوين الأعمدة المكررة غير مدعومة.")
                if reader.line_num > 1:
                    raise DataAnalysisError("تعذر تحديد صف العناوين بوضوح.")

                columns: list[list[str]] = [[] for _ in names]
                seen_rows: set[str] = set()
                duplicate_rows = 0
                row_count = 0
                truncated = False
                for raw_row in reader:
                    if not raw_row or not any(str(cell or "").strip() for cell in raw_row):
                        continue
                    if row_count >= limit:
                        truncated = True
                        break
                    if len(raw_row) > len(names):
                        raw_row = raw_row[:len(names)]
                    elif len(raw_row) < len(names):
                        raw_row = raw_row + [""] * (len(names) - len(raw_row))
                    row_hash = self._digest_row(raw_row)
                    if row_hash in seen_rows:
                        duplicate_rows += 1
                    elif len(seen_rows) < self.MAX_DISTINCT:
                        seen_rows.add(row_hash)
                    for index, value in enumerate(raw_row):
                        columns[index].append(str(value or "").strip()[:2_000])
                    row_count += 1
        except DataAnalysisError:
            raise
        except UnicodeDecodeError:
            raise DataAnalysisError(
                "ترميز CSV غير مدعوم؛ احفظ نسخة UTF-8 ثم أعد التحليل."
            ) from None
        except (OSError, csv.Error, StopIteration) as exc:
            raise DataAnalysisError(
                f"تعذر تحليل CSV ({type(exc).__name__})."
            ) from None
        return path, names, columns, row_count, duplicate_rows, truncated

    def analyze_csv(self, file_path: str | Path, max_rows: int = 5_000) -> dict[str, Any]:
        path, names, columns, row_count, duplicate_rows, truncated = self._read_csv(file_path, max_rows)

        summaries = []
        for name, values in zip(names, columns):
            nonempty = [value for value in values if value]
            numeric = [number for value in nonempty
                       if (number := self._cell_number(value)) is not None]
            distinct = len(set(nonempty))
            base = {
                "name": name,
                "kind": "numeric" if nonempty and len(numeric) == len(nonempty) else "categorical",
                "non_empty": len(nonempty),
                "missing": row_count - len(nonempty),
                "distinct": distinct,
            }
            if base["kind"] == "numeric":
                base["statistics"] = {
                    "min": min(numeric),
                    "max": max(numeric),
                    "mean": round(statistics.fmean(numeric), 6),
                    "median": statistics.median(numeric),
                }
            summaries.append(base)

        return {
            "file": path.name,
            "rows_analyzed": row_count,
            "columns": len(names),
            "duplicate_rows": duplicate_rows,
            "truncated": truncated,
            "columns_profile": summaries,
            "privacy": "Aggregate statistics only; source rows and category values are not returned.",
        }

    # ---- المرحلة 16: ارتباطات وتوزيعات ومقارنات مجموعات — إحصاء صافٍ بلا numpy

    def _numeric_pairs(self, names: list[str], columns: list[list[str]]) -> dict[str, list[float]]:
        return {
            name: [number for value in values
                   if (number := self._cell_number(value)) is not None]
            for name, values in zip(names, columns)
        }

    def correlations(self, file_path: str | Path, max_rows: int = 5_000) -> dict[str, Any]:
        """ارتباط بيرسون بين كل زوج أعمدة رقمية — ارتباط لا يعني سببية."""
        path, names, columns, row_count, _dups, truncated = self._read_csv(file_path, max_rows)
        numeric = {name: values for name, values in self._numeric_pairs(names, columns).items()
                   if len(values) >= 3}
        keys = sorted(numeric)
        pairs = []
        for i, a in enumerate(keys):
            for b in keys[i + 1:]:
                va, vb = numeric[a], numeric[b]
                # أزواج متموضعة: الصفوف التي فيها القيمتان معًا
                ia = {name: values for name, values in zip(names, columns)}[a]
                ib = {name: values for name, values in zip(names, columns)}[b]
                xa, xb = [], []
                for x, y in zip(ia, ib):
                    nx, ny = self._cell_number(x), self._cell_number(y)
                    if nx is not None and ny is not None:
                        xa.append(nx)
                        xb.append(ny)
                n = len(xa)
                if n < 3:
                    continue
                mean_a, mean_b = statistics.fmean(xa), statistics.fmean(xb)
                cov = sum((x - mean_a) * (y - mean_b) for x, y in zip(xa, xb))
                var_a = sum((x - mean_a) ** 2 for x in xa)
                var_b = sum((y - mean_b) ** 2 for y in xb)
                denom = math.sqrt(var_a * var_b)
                r = round(cov / denom, 4) if denom else 0.0
                pairs.append({"a": a, "b": b, "n": n,
                              "pearson_r": max(-1.0, min(1.0, r)),
                              "strength": ("strong" if abs(r) >= 0.7 else
                                           "moderate" if abs(r) >= 0.4 else "weak")})
        return {"file": path.name, "rows_analyzed": row_count, "pairs": pairs,
                "note": "الارتباط لا يعني السببية؛ القيم الحقيقية فقط دخلت الحساب.",
                "truncated": truncated}

    def distribution(self, file_path: str | Path, column: str,
                     max_rows: int = 5_000, bins: int = 10) -> dict[str, Any]:
        """توزيع عمود رقمي: سلال محكومة + أرباع — بدون إرجاع صفوف المصدر."""
        path, names, columns, row_count, _dups, truncated = self._read_csv(file_path, max_rows)
        if column not in names:
            raise DataAnalysisError(f"العمود غير موجود: {column}")
        values = [number for value in columns[names.index(column)]
                  if (number := self._cell_number(value)) is not None]
        if len(values) < 5:
            raise DataAnalysisError("العمود يحتاج 5 قيم رقمية على الأقل للتوزيع.")
        try:
            count = max(2, min(int(bins), 30))
        except (TypeError, ValueError):
            count = 10
        lo, hi = min(values), max(values)
        span = hi - lo
        histogram = []
        if span == 0:
            histogram.append({"bin": f"[{lo}]", "count": len(values)})
        else:
            width = span / count
            counts = [0] * count
            for value in values:
                index = min(count - 1, int((value - lo) / width))
                counts[index] += 1
            for index, c in enumerate(counts):
                histogram.append({
                    "bin": f"[{round(lo + index * width, 4)}، {round(lo + (index + 1) * width, 4)})",
                    "count": c})
        quantiles = {f"q{q}": round(statistics.quantiles(values, n=4, method='inclusive')[q - 1], 6)
                     for q in (1, 2, 3)}
        return {"file": path.name, "column": column, "n": len(values),
                "min": lo, "max": hi, "mean": round(statistics.fmean(values), 6),
                "median": statistics.median(values), "quantiles": quantiles,
                "histogram": histogram, "truncated": truncated,
                "privacy": "تجميعات فقط؛ لا صفوف مصدر تُرجَع."}

    def group_compare(self, file_path: str | Path, group_column: str, value_column: str,
                      max_rows: int = 5_000, max_groups: int = 20) -> dict[str, Any]:
        """مقارنة مجموعات: متوسط/وسيط/عدد لعمود رقمي حسب عمود فئوي."""
        path, names, columns, row_count, _dups, truncated = self._read_csv(file_path, max_rows)
        for needed in (group_column, value_column):
            if needed not in names:
                raise DataAnalysisError(f"العمود غير موجود: {needed}")
        gi, vi = names.index(group_column), names.index(value_column)
        groups: dict[str, list[float]] = {}
        for g, v in zip(columns[gi], columns[vi]):
            number = self._cell_number(v)
            if not g or number is None:
                continue
            groups.setdefault(g[:120], []).append(number)
        if not groups:
            raise DataAnalysisError("لا توجد قيم رقمية مقترنة بمجموعات غير فارغة.")
        if len(groups) > max(1, int(max_groups)):
            raise DataAnalysisError(f"عدد المجموعات يتجاوز الحد ({max_groups}). صغّر البيانات أو حدد لاحقًا.")
        rows = []
        for name, values in sorted(groups.items(), key=lambda kv: -len(kv[1])):
            rows.append({"group": name, "count": len(values),
                         "mean": round(statistics.fmean(values), 6),
                         "median": statistics.median(values),
                         "min": min(values), "max": max(values)})
        return {"file": path.name, "group_column": group_column,
                "value_column": value_column, "rows_analyzed": row_count,
                "groups": rows, "truncated": truncated,
                "privacy": "إحصاءات المجموعات فقط؛ لا قيم صفوف فردية تُرجَع."}
