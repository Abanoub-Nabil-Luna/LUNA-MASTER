"""Bounded, local-only table profiling (CSV, JSON, Excel) for VEIO's data-science capability.

The analyzer uses Python's standard library, never executes formulas/macros,
never uploads rows, and returns aggregate statistics only. Reads are restricted
to the project folder and familiar user data folders; the caller still routes
this operation through VEIO's explicit privacy_read approval gate.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import statistics
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any


class DataAnalysisError(ValueError):
    """A table input (CSV/JSON/Excel) is unsupported, unsafe, or outside resource limits."""


def _xml_local(tag: Any) -> str:
    """الاسم المحلي لعنصر XML بغض النظر عن مساحة الأسماء."""
    return str(tag).rsplit("}", 1)[-1]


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
        suffix = Path(value).suffix.lower()
        if suffix in (".json", ".xlsx", ".xlsm"):
            path_message = "اكتب مسار ملف بيانات صالحًا."
            format_message = "تحليل البيانات الحالي يقبل CSV أو JSON أو Excel فقط."
            size_message = "حجم الملف أكبر من 8 ميجابايت."
        else:
            # اللواحق غير المعروفة (مثل ‎.txt) تحتفظ برسائل CSV الحرفية بعقد
            # الاختبارات القائمة في tests/test_luna_data_analysis.py.
            path_message = "اكتب مسار ملف CSV صالحًا."
            format_message = "تحليل البيانات الحالي يقبل CSV فقط."
            size_message = "حجم CSV أكبر من 8 ميجابايت."
        return self._resolve_local_file(
            value,
            allowed_suffixes=(".csv", ".json", ".xlsx", ".xlsm"),
            max_file_bytes=self.MAX_FILE_BYTES,
            path_message=path_message,
            format_message=format_message,
            size_message=size_message,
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
        suffix = path.suffix.lower()
        if suffix == ".json":
            return self._read_json_table(path, max_rows)
        if suffix in (".xlsx", ".xlsm"):
            return self._read_xlsx_table(path, max_rows)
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

    def read_user_table(self, file_path: str | Path, max_rows: int = 5_000) -> dict[str, Any]:
        """ملخص جدول المستخدم (CSV/JSON/Excel): أسماء الأعمدة والأعداد فقط.

        قراءة عرض آمنة بلا قيم صفوف فردية؛ التوجيه الداخلي عبر _read_csv
        الذي يحل المسار ويوجه حسب اللاحقة إلى القارئ المناسب.
        """
        path, names, _columns, row_count, duplicate_rows, truncated = self._read_csv(
            file_path, max_rows
        )
        return {
            "file": path.name,
            "format": path.suffix.lower().lstrip(".") or "csv",
            "columns": names,
            "row_count": row_count,
            "duplicate_rows": duplicate_rows,
            "truncated": truncated,
            "privacy": "أسماء الأعمدة والأعداد فقط؛ لا قيم صفوف فردية تُرجَع.",
        }

    def _table_from_rows(
        self, path: Path, header: list[str], rows: list[list[str]], truncated: bool
    ):
        """تحقق مشترك لبنية الجدول: عناوين صالحة، حد أعمدة، ثم بناء الأعمدة."""
        if not header:
            raise DataAnalysisError("الملف لا يحتوي صف عناوين.")
        if len(header) > self.MAX_COLUMNS:
            raise DataAnalysisError(f"عدد الأعمدة يتجاوز الحد ({self.MAX_COLUMNS}).")
        header = [str(name)[: self.MAX_HEADER_CHARS] for name in header]
        seen: set[str] = set()
        for name in header:
            if name in seen:
                raise DataAnalysisError("عناوين الأعمدة المكررة غير مسموحة.")
            seen.add(name)
        width = len(header)
        normalized: list[list[str]] = []
        for row in rows[: self.MAX_ROWS]:
            cells = ["" if cell is None else str(cell) for cell in row[:width]]
            if len(cells) < width:
                cells.extend([""] * (width - len(cells)))
            normalized.append(cells)
        counts: dict[tuple[str, ...], int] = {}
        for row in normalized:
            key = tuple(row)
            counts[key] = counts.get(key, 0) + 1
        duplicate_rows = sum(value - 1 for value in counts.values() if value > 1)
        columns: list[list[str]] = [[] for _ in header]
        for row in normalized:
            for index, cell in enumerate(row):
                columns[index].append(cell)
        return path, header, columns, len(normalized), duplicate_rows, truncated

    def _read_json_table(self, path: Path, max_rows: int = 5_000):
        """قراءة JSON جدولي: قائمة كائنات أو كائن أعمدة — بلا تنفيذ أي تعبير."""
        try:
            limit = max(1, min(int(max_rows), self.MAX_ROWS))
        except (TypeError, ValueError, OverflowError):
            raise DataAnalysisError("حد الصفوف غير صالح.") from None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except DataAnalysisError:
            raise
        except (OSError, ValueError) as exc:
            raise DataAnalysisError(f"تعذر تحليل JSON ({type(exc).__name__}).") from None
        if isinstance(payload, list) and all(isinstance(item, dict) for item in payload):
            header: list[str] = []
            seen_keys: set[str] = set()
            for record in payload:
                for key in record.keys():
                    if key not in seen_keys:
                        seen_keys.add(key)
                        header.append(str(key))
            rows = [[record.get(key) for key in header] for record in payload]
            truncated = len(rows) > limit
            return self._table_from_rows(path, header, rows[:limit], truncated)
        if (
            isinstance(payload, dict)
            and payload
            and all(isinstance(value, list) for value in payload.values())
        ):
            header = [str(key) for key in payload.keys()]
            length = max((len(values) for values in payload.values()), default=0)
            truncated = length > limit
            rows = []
            for index in range(min(length, limit)):
                rows.append(
                    [
                        payload[key][index] if index < len(payload[key]) else None
                        for key in payload.keys()
                    ]
                )
            return self._table_from_rows(path, header, rows, truncated)
        raise DataAnalysisError("بنية JSON غير مدعومة: استخدم قائمة كائنات أو كائن أعمدة.")

    def _read_xlsx_table(self, path: Path, max_rows: int = 5_000):
        """قراءة Excel (xlsx/xlsm) عبر XML فقط: بلا تنفيذ صيغ ولا وحدات ماكرو."""
        try:
            limit = max(1, min(int(max_rows), self.MAX_ROWS))
        except (TypeError, ValueError, OverflowError):
            raise DataAnalysisError("حد الصفوف غير صالح.") from None
        try:
            with zipfile.ZipFile(path) as archive:
                shared = self._xlsx_shared_strings(archive)
                sheet_name = "xl/worksheets/sheet1.xml"
                if sheet_name not in archive.namelist():
                    candidates = sorted(
                        name
                        for name in archive.namelist()
                        if name.startswith("xl/worksheets/sheet") and name.endswith(".xml")
                    )
                    if not candidates:
                        raise DataAnalysisError("ملف Excel لا يحتوي أوراق عمل مقروءة.")
                    sheet_name = candidates[0]
                root = ET.fromstring(archive.read(sheet_name))
        except DataAnalysisError:
            raise
        except (OSError, KeyError, zipfile.BadZipFile, ET.ParseError) as exc:
            raise DataAnalysisError(f"تعذر قراءة ملف Excel ({type(exc).__name__}).") from None
        rows: list[list[str]] = []
        for row_element in root.iter():
            if _xml_local(row_element.tag) != "row":
                continue
            cells: dict[int, str] = {}
            sequential = 0
            for cell in row_element:
                if _xml_local(cell.tag) != "c":
                    continue
                position = sequential
                letters = "".join(ch for ch in (cell.get("r") or "") if ch.isalpha()).upper()
                if letters:
                    position = 0
                    for ch in letters:
                        position = position * 26 + (ord(ch) - ord("A") + 1)
                    position -= 1
                cells[position] = self._xlsx_cell_text(cell, shared)
                sequential += 1
            if cells:
                width = max(cells) + 1
                rows.append([cells.get(index, "") for index in range(width)])
        if not rows:
            raise DataAnalysisError("ملف Excel لا يحتوي صف عناوين.")
        header = rows[0]
        truncated = (len(rows) - 1) > limit
        return self._table_from_rows(path, header, rows[1 : limit + 1], truncated)

    @staticmethod
    def _xlsx_shared_strings(archive: "zipfile.ZipFile") -> list[str]:
        """سلاسل Excel المشتركة اختيارية: غيابها ليس خطأ."""
        try:
            root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
        except KeyError:
            return []
        return [
            "".join((node.text or "") for node in item.iter() if _xml_local(node.tag) == "t")
            for item in root.iter()
            if _xml_local(item.tag) == "si"
        ]

    @staticmethod
    def _xlsx_cell_text(cell: "ET.Element", shared: list[str]) -> str:
        """نص خلية Excel: مشتركة أو داخلية أو قيمة خام — بلا تفسير صيغ."""
        kind = cell.get("t")
        if kind == "s":
            numbers = [node.text or "" for node in cell.iter() if _xml_local(node.tag) == "v"]
            if numbers and numbers[0].isdigit() and int(numbers[0]) < len(shared):
                return shared[int(numbers[0])]
            return ""
        if kind == "inlineStr":
            return "".join((node.text or "") for node in cell.iter() if _xml_local(node.tag) == "t")
        numbers = [node.text or "" for node in cell.iter() if _xml_local(node.tag) == "v"]
        return numbers[0] if numbers else ""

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

    # ---------------- نظام #16: طبقة الرسوم النصية فوق التحليل الموجود ----------------
    @staticmethod
    def render_bars(items: list[tuple[str, float]], width: int = 40) -> str:
        """أعمدة ASCII نصية من أزواج (تسمية، قيمة) — عرض فقط بلا مكتبات خارجية."""
        clean = [(str(label).strip()[:40], float(value)) for label, value in items
                 if isinstance(value, (int, float)) and math.isfinite(float(value))]
        if not clean:
            raise DataAnalysisError("لا توجد قيم رقمية لرسم الأعمدة.")
        width = max(10, min(80, int(width)))
        peak = max(abs(value) for _, value in clean) or 1.0
        lines = []
        for label, value in clean:
            length = int(round(width * abs(value) / peak))
            bar = '#' * length if value > 0 else ('-' * length if value < 0 else '')
            suffix = ' ' + bar if bar else ' (صفر)'
            lines.append(f"{label:40}{suffix}")
        return "\n".join(lines)

    def distribution_chart(self, file_path: str | Path, column: str,
                           max_rows: int = 5_000, bins: int = 10,
                           width: int = 40) -> dict[str, Any]:
        """مخطط توزيع نصي فوق distribution الحالي — نفس الحدود والخصوصية."""
        report = self.distribution(file_path, column, max_rows=max_rows, bins=bins)
        items = [(entry["bin"], entry["count"]) for entry in report["histogram"]]
        return {"file": report["file"], "column": report["column"],
                "chart": self.render_bars(items, width=width),
                "source": "distribution", "privacy": report["privacy"]}

    def group_compare_chart(self, file_path: str | Path, group_column: str,
                            value_column: str, max_rows: int = 5_000,
                            max_groups: int = 20, width: int = 40) -> dict[str, Any]:
        """مخطط أعمدة لمتوسطات المجموعات فوق group_compare الحالي."""
        report = self.group_compare(file_path, group_column, value_column,
                                    max_rows=max_rows, max_groups=max_groups)
        items = [(row["group"], row["mean"]) for row in report["groups"]]
        return {"file": report["file"], "group_column": report["group_column"],
                "value_column": report["value_column"],
                "chart": self.render_bars(items, width=width),
                "note": "طول العمود يتناسب مع القيمة المطلقة؛ السالب يُرسم بشرطات.",
                "source": "group_compare", "privacy": report["privacy"]}