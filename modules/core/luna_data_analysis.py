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
from collections import Counter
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

    def _resolve_input(self, value: str | Path) -> Path:
        raw = str(value or "").strip()
        if not raw or len(raw) > 1024:
            raise DataAnalysisError("اكتب مسار ملف CSV صالحًا.")
        candidate = Path(raw).expanduser()
        if candidate.is_symlink():
            raise DataAnalysisError("روابط الملفات الرمزية غير مسموح بها.")
        try:
            resolved = candidate.resolve(strict=True)
        except (OSError, RuntimeError):
            raise DataAnalysisError("ملف CSV غير موجود أو يتعذر الوصول إليه.") from None
        if not resolved.is_file():
            raise DataAnalysisError("المسار المحدد ليس ملفًا.")
        if resolved.suffix.casefold() != ".csv":
            raise DataAnalysisError("تحليل البيانات الحالي يقبل CSV فقط.")
        if not any(resolved.is_relative_to(root) for root in self.allowed_roots):
            raise DataAnalysisError(
                "لخصوصية البيانات، التحليل مسموح داخل مجلد المشروع أو Desktop/Downloads/Documents/Pictures فقط."
            )
        try:
            if resolved.stat().st_size > self.MAX_FILE_BYTES:
                raise DataAnalysisError("حجم CSV أكبر من 8 ميجابايت.")
        except OSError:
            raise DataAnalysisError("تعذر قراءة معلومات الملف.") from None
        return resolved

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

    def analyze_csv(self, file_path: str | Path, max_rows: int = 5_000) -> dict[str, Any]:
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
