# -*- coding: utf-8 -*-
"""Permission-gated access to already-open Microsoft Office applications.

The adapter ports the useful app-specific COM patterns from Microsoft UFO into
VEIO's own Python runtime. It deliberately uses GetActiveObject only: it never
starts Word, Excel or PowerPoint, never opens a file, never runs a macro, and
never saves automatically after an edit.
"""
from __future__ import annotations

import os
import re
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator

from modules.foundation.secrets import TOKEN_PATTERNS

_APPS = {
    "word": ("Word.Application", "Documents"),
    "excel": ("Excel.Application", "Workbooks"),
    "powerpoint": ("PowerPoint.Application", "Presentations"),
}
_MAX_READ_CHARS = 5_000
_MAX_WORKSHEETS = 12
_MAX_ROWS = 60
_MAX_COLUMNS = 12
_MAX_SLIDES = 25
_MAX_SHAPES_PER_SLIDE = 20

# المصدر الوحيد لأنماط التوكينات هو foundation.secrets (حارس المعمارية)؛
# النمط الثاني أنماط سياق (كلمة مفتاحية ثم قيمة) وليس توكينًا بصيغة معروفة.
_SECRET_PATTERNS = (
    re.compile(
        "|".join(pattern.pattern for _, pattern in TOKEN_PATTERNS),
        re.IGNORECASE,
    ),
    re.compile(r"(?i)\b(password|passwd|passcode|client_secret|access_token|"
               r"refresh_token|api_key|authorization)\s*[:=]\s*[^\s,;]+"),
)


class OfficeAutomationError(RuntimeError):
    """Safe, user-facing error from the local Office COM adapter."""


def _redact_text(value: Any, limit: int = _MAX_READ_CHARS) -> str:
    text = str(value or "")
    for pattern in _SECRET_PATTERNS:
        text = pattern.sub("[قيمة حساسة محجوبة]", text)
    return text[:limit]


def _collection_item(collection: Any, index: int) -> Any:
    try:
        return collection.Item(index)
    except Exception:
        return collection(index)


def _collection_items(collection: Any, limit: int) -> list[Any]:
    try:
        count = max(0, int(collection.Count))
    except Exception as exc:
        raise OfficeAutomationError("تعذر قراءة قائمة مستندات Office.") from None
    result = []
    for index in range(1, min(count, limit) + 1):
        try:
            result.append(_collection_item(collection, index))
        except Exception:
            continue
    return result


def _safe_name(document: Any) -> str:
    try:
        name = str(document.Name or "").strip()
    except Exception:
        name = ""
    return name[:180] or "(مستند بدون اسم)"


def _normalize_app(app: str) -> str:
    value = str(app or "").strip().casefold()
    aliases = {"power point": "powerpoint", "ppt": "powerpoint", "doc": "word", "xls": "excel"}
    value = aliases.get(value, value)
    if value not in _APPS:
        raise OfficeAutomationError("حدد التطبيق: word أو excel أو powerpoint.")
    return value


class WindowsOfficeBridge:
    """Bounded Office read/write operations with injected central authorization."""

    def __init__(
        self,
        authorize: Callable[[str, str, str], None],
        app_factory: Callable[[str], Any] | None = None,
    ) -> None:
        if not callable(authorize):
            raise ValueError("A central Office authorization callback is required.")
        if app_factory is not None and not callable(app_factory):
            raise ValueError("app_factory must be callable.")
        self._authorize = authorize
        self._app_factory = app_factory

    @staticmethod
    def is_available() -> tuple[bool, str]:
        if os.name != "nt":
            return False, "أتمتة Office عبر COM متاحة على Windows فقط."
        try:
            import win32com.client  # noqa: F401
            import pythoncom  # noqa: F401
        except ImportError:
            return False, "pywin32 غير مثبت؛ ثبّت المتطلب الاختياري لتفعيل Office COM."
        return True, ""

    @contextmanager
    def _com_apartment(self) -> Iterator[None]:
        if self._app_factory is not None:
            yield
            return
        if os.name != "nt":
            raise OfficeAutomationError("أتمتة Office عبر COM متاحة على Windows فقط.")
        try:
            import pythoncom
            pythoncom.CoInitialize()
        except Exception as exc:
            raise OfficeAutomationError(
                f"تعذر تهيئة جلسة COM ({type(exc).__name__})."
            ) from None
        try:
            yield
        finally:
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass

    def _application(self, app: str) -> Any:
        normalized = _normalize_app(app)
        prog_id, _collection = _APPS[normalized]
        if self._app_factory is not None:
            try:
                application = self._app_factory(prog_id)
            except Exception as exc:
                raise OfficeAutomationError(
                    f"تعذر الاتصال بالتطبيق المفتوح ({type(exc).__name__})."
                ) from None
        else:
            try:
                from win32com.client import GetActiveObject
                application = GetActiveObject(prog_id)
            except Exception:
                raise OfficeAutomationError(
                    f"{normalized}: لا توجد جلسة Office مفتوحة. افتح التطبيق والمستند أولًا."
                ) from None
        if application is None:
            raise OfficeAutomationError(
                f"{normalized}: لا توجد جلسة Office مفتوحة. افتح التطبيق والمستند أولًا."
            )
        return application

    def _documents(self, application: Any, app: str) -> list[Any]:
        collection_name = _APPS[app][1]
        try:
            collection = getattr(application, collection_name)
        except Exception:
            raise OfficeAutomationError("تعذر الوصول إلى مستندات التطبيق المفتوح.") from None
        return _collection_items(collection, 50)

    def _find_document(self, application: Any, app: str, document_name: str) -> Any:
        requested = str(document_name or "").strip()
        if not requested or len(requested) > 180:
            raise OfficeAutomationError("اكتب اسم المستند الظاهر في قائمة Office.")
        matches = [
            item for item in self._documents(application, app)
            if _safe_name(item).casefold() == requested.casefold()
        ]
        if not matches:
            raise OfficeAutomationError("لم أجد مستندًا مفتوحًا بهذا الاسم.")
        if len(matches) > 1:
            raise OfficeAutomationError("اسم المستند غير فريد؛ أغلق النسخ المكررة أو استخدم اسمًا مختلفًا.")
        return matches[0]

    def list_open_documents(self, app: str) -> dict:
        normalized = _normalize_app(app)
        self._authorize(
            "privacy_read",
            "office_list_open_documents",
            f"List names of currently open {normalized} documents; do not read document contents.",
        )
        with self._com_apartment():
            application = self._application(normalized)
            documents = self._documents(application, normalized)
            rows = [{"name": _safe_name(item)} for item in documents]
            return {
                "application": normalized,
                "count": len(rows),
                "documents": rows,
                "note": "تم الاتصال بجلسة مفتوحة فقط؛ لم يتم تشغيل التطبيق أو فتح ملفات.",
            }

    def read_open_document(
        self, app: str, document_name: str, *, max_chars: int = 2_000
    ) -> dict:
        normalized = _normalize_app(app)
        try:
            char_limit = max(100, min(_MAX_READ_CHARS, int(max_chars)))
        except (TypeError, ValueError):
            char_limit = 2_000
        self._authorize(
            "privacy_read",
            "office_read_open_document",
            f"Read up to {char_limit} characters or bounded cell/slide previews from open {normalized} document {document_name!r}; content may be sent to the selected AI provider.",
        )
        with self._com_apartment():
            application = self._application(normalized)
            document = self._find_document(application, normalized, document_name)
            if normalized == "word":
                content = self._read_word(document, char_limit)
            elif normalized == "excel":
                content = self._read_excel(document, char_limit)
            else:
                content = self._read_powerpoint(document, char_limit)
            return {
                "application": normalized,
                "document": _safe_name(document),
                "content": content,
                "max_chars": char_limit,
            }

    @staticmethod
    def _read_word(document: Any, limit: int) -> str:
        try:
            body = document.Content
            end = min(int(body.End), limit)
            content = document.Range(0, end).Text
            return _redact_text(content, limit)
        except Exception:
            raise OfficeAutomationError("تعذر قراءة نص مستند Word المحدد.") from None

    @staticmethod
    def _read_excel(workbook: Any, limit: int) -> str:
        rows: list[str] = []
        remaining = limit
        try:
            sheets = workbook.Worksheets
            for sheet in _collection_items(sheets, _MAX_WORKSHEETS):
                if remaining <= 0:
                    rows.append("[تم اختصار معاينة Excel حسب الحد]")
                    break
                name = _safe_name(sheet)
                used = sheet.UsedRange
                start_row = max(1, int(used.Row))
                start_col = max(1, int(used.Column))
                row_count = min(_MAX_ROWS, max(0, int(used.Rows.Count)))
                col_count = min(_MAX_COLUMNS, max(0, int(used.Columns.Count)))
                if not row_count or not col_count:
                    rows.append(f"[ورقة: {name} — فارغة]")
                    continue
                end_row = start_row + row_count - 1
                end_col = start_col + col_count - 1
                values = sheet.Range(
                    sheet.Cells(start_row, start_col),
                    sheet.Cells(end_row, end_col),
                ).Value
                if row_count == 1 and col_count == 1:
                    matrix = [[values]]
                else:
                    matrix = values if isinstance(values, (tuple, list)) else [[values]]
                rows.append(f"[ورقة: {name}]")
                for row in list(matrix or [])[:row_count]:
                    cells = row if isinstance(row, (tuple, list)) else [row]
                    line = " | ".join(_redact_text(value, 300) for value in list(cells)[:col_count])
                    if len(line) > remaining:
                        line = line[:remaining]
                    rows.append(line)
                    remaining -= len(line) + 1
                    if remaining <= 0:
                        break
            return "\n".join(rows)[:limit]
        except OfficeAutomationError:
            raise
        except Exception:
            raise OfficeAutomationError("تعذر قراءة معاينة محدودة من مصنف Excel.") from None

    @staticmethod
    def _read_powerpoint(presentation: Any, limit: int) -> str:
        rows: list[str] = []
        remaining = limit
        try:
            slides = presentation.Slides
            count = min(int(slides.Count), _MAX_SLIDES)
            for slide_index in range(1, count + 1):
                slide = _collection_item(slides, slide_index)
                slide_lines = [f"[الشريحة {slide_index}]"]
                shapes = slide.Shapes
                for shape_index in range(1, min(int(shapes.Count), _MAX_SHAPES_PER_SLIDE) + 1):
                    shape = _collection_item(shapes, shape_index)
                    try:
                        text_frame = shape.TextFrame
                        if not bool(text_frame.HasText):
                            continue
                        value = _redact_text(text_frame.TextRange.Text, 500)
                    except Exception:
                        continue
                    if value:
                        slide_lines.append(value)
                block = "\n".join(slide_lines)
                block = block[:remaining]
                rows.append(block)
                remaining -= len(block)
                if remaining <= 0:
                    rows.append("[تم اختصار معاينة PowerPoint حسب الحد]")
                    break
            return "\n".join(rows)[:limit]
        except Exception:
            raise OfficeAutomationError("تعذر قراءة معاينة محدودة من عرض PowerPoint.") from None

    def append_word_text(self, document_name: str, text: str) -> str:
        value = str(text or "")
        if not value or len(value) > 2_000:
            raise OfficeAutomationError("النص مطلوب وبحد أقصى 2000 حرف.")
        self._authorize(
            "app_control",
            "office_append_word_text",
            f"Append {len(value)} characters to the end of the already-open Word document {document_name!r}; changes remain unsaved.",
        )
        with self._com_apartment():
            document = self._find_document(self._application("word"), "word", document_name)
            try:
                document.Content.InsertAfter(value)
            except Exception:
                raise OfficeAutomationError("تعذر إضافة النص إلى مستند Word المفتوح.") from None
        return "تمت إضافة النص إلى مستند Word المفتوح داخل الذاكرة؛ لم يتم حفظه على القرص."

    def set_excel_cell(self, workbook_name: str, sheet_name: str, address: str, value: str) -> str:
        cell = str(address or "").strip().upper()
        text = str(value or "")
        if not re.fullmatch(r"[A-Z]{1,3}[1-9][0-9]{0,6}", cell) or len(text) > 2_000:
            raise OfficeAutomationError("حدد خلية Excel بصيغة A1 ونصًا حتى 2000 حرف.")
        match = re.fullmatch(r"([A-Z]{1,3})([1-9][0-9]{0,6})", cell)
        column = 0
        for char in match.group(1):
            column = column * 26 + ord(char) - 64
        row = int(match.group(2))
        if column > 16_384 or row > 1_048_576:
            raise OfficeAutomationError("عنوان الخلية خارج حدود ورقة Excel.")
        self._authorize(
            "app_control",
            "office_set_excel_cell",
            f"Set one cell ({cell}) in sheet {sheet_name!r} of open Excel workbook {workbook_name!r}; changes remain unsaved.",
        )
        with self._com_apartment():
            workbook = self._find_document(self._application("excel"), "excel", workbook_name)
            try:
                sheet = next(
                    item for item in _collection_items(workbook.Worksheets, 200)
                    if _safe_name(item).casefold() == str(sheet_name or "").strip().casefold()
                )
                sheet.Range(cell).Value = text
            except StopIteration:
                raise OfficeAutomationError("لم أجد ورقة Excel بهذا الاسم.") from None
            except Exception:
                raise OfficeAutomationError("تعذر تعديل خلية Excel المحددة.") from None
        return f"تم تعديل الخلية {cell} في الذاكرة؛ لم يتم حفظ المصنف على القرص."

    def add_powerpoint_slide(self, presentation_name: str, title: str, body: str) -> str:
        heading = str(title or "").strip()
        content = str(body or "").strip()
        if not heading or len(heading) > 180 or len(content) > 2_000:
            raise OfficeAutomationError("عنوان الشريحة مطلوب وبحد أقصى 180 حرفًا، والمتن حتى 2000 حرف.")
        self._authorize(
            "app_control",
            "office_add_powerpoint_slide",
            f"Add one title-and-content slide to the already-open PowerPoint presentation {presentation_name!r}; changes remain unsaved.",
        )
        with self._com_apartment():
            presentation = self._find_document(
                self._application("powerpoint"), "powerpoint", presentation_name
            )
            try:
                slide = presentation.Slides.Add(int(presentation.Slides.Count) + 1, 2)
                slide.Shapes.Title.TextFrame.TextRange.Text = heading
                slide.Shapes.Placeholders(2).TextFrame.TextRange.Text = content
            except Exception:
                raise OfficeAutomationError("تعذر إضافة شريحة إلى العرض المفتوح.") from None
        return "تمت إضافة الشريحة إلى العرض في الذاكرة؛ لم يتم حفظه على القرص."

    def save_open_document(self, app: str, document_name: str) -> str:
        normalized = _normalize_app(app)
        self._authorize(
            "app_control",
            "office_save_open_document",
            f"Save the already-open {normalized} document {document_name!r} to its existing path (no Save As).",
        )
        with self._com_apartment():
            document = self._find_document(self._application(normalized), normalized, document_name)
            try:
                document.Save()
            except Exception:
                raise OfficeAutomationError("تعذر حفظ مستند Office المفتوح.") from None
        return "تم حفظ المستند المفتوح إلى مساره الحالي."
