"""Report citation validator: markers vs declared references (pure, exact).

Checks that every citation marker inside an Arabic report has a matching
declared reference, وكل مرجع معلن مستشهد به فعليًا — تقرير بمرجع ميت أو
مرجع يتيم ليس تقريرًا سليمًا. الأنماط صريحة وقابلة للاختبار: [مرجع-12]،
والقائمة تعلن مراجع بمعرفات وأوصاف. لا تحليل دلالي — مطابقة بنيوية حتمية.

Design:
- Reference: معرف بنمط صارم + وصف غير فارغ؛
- validate_citations(text, references): كل علامة داخل النص لها مرجع معلن
  (citations_missing_declared)، وكل مرجع معلن مستشهد به (references_unused)؛
- التكرارات في القائمة أو الاستشهاد مرصودة بأكواد دقيقة؛
- render_validation: تقرير عربي حتمي.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# حدود وأنماط صريحة.
_MAX_REFERENCES = 200
_MAX_ID = 40
_MAX_TEXT = 300
_MARKER_RE = re.compile(r"\[مرجع-([0-9a-z_-]{1,40})\]")
_ID_RE = re.compile(r"^[0-9a-z_-]{1,40}$")


class CitationError(ValueError):
    """خطأ استخدام مدقق الإحالات: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Reference:
    """مرجع معلن: معرف بنمط صارم ووصف غير فارغ."""

    ref_id: str
    description: str

    def __post_init__(self) -> None:
        if not isinstance(self.ref_id, str) or not _ID_RE.match(self.ref_id):
            raise CitationError("ref_id_invalid", "معرف المرجع يجب أن يطابق النمط: " + _ID_RE.pattern)
        if not isinstance(self.description, str) or not self.description.strip() or len(self.description) > _MAX_TEXT:
            raise CitationError("description_invalid", "وصف المرجع نص غير فارغ ضمن السقف")


@dataclass(frozen=True)
class CitationReport:
    """نتيجة الفحص: قوائم دقيقة + حكم سليم/غير سليم."""

    cited: tuple[str, ...]
    missing_declared: tuple[str, ...]
    unused_declared: tuple[str, ...]
    duplicate_markers: tuple[str, ...]
    duplicate_references: tuple[str, ...]

    @property
    def valid(self) -> bool:
        return not (self.missing_declared or self.unused_declared or self.duplicate_markers or self.duplicate_references)


def validate_citations(text: str, references: list[Reference]) -> CitationReport:
    """يفحص مطابقة علامات الاستشهاد مع المراجع المعلنة حتميًا."""
    if not isinstance(text, str):
        raise CitationError("text_invalid", "نص التقرير يجب أن يكون نصًا")
    if len(text) > 200_000:
        raise CitationError("text_too_long", "نص التقرير أطول من السقف")
    if not isinstance(references, list):
        raise CitationError("references_invalid", "المراجع يجب أن تكون قائمة")
    if len(references) > _MAX_REFERENCES:
        raise CitationError("too_many_references", "عدد المراجع يتجاوز السقف: " + str(_MAX_REFERENCES))
    for reference in references:
        if not isinstance(reference, Reference):
            raise CitationError("reference_invalid", "كل مرجع يجب أن يكون Reference")
    declared_ids = [reference.ref_id for reference in references]
    duplicate_references = tuple(sorted({ref_id for ref_id in declared_ids if declared_ids.count(ref_id) > 1}))
    declared = set(declared_ids)
    marker_ids = _MARKER_RE.findall(text)
    cited: list[str] = []
    seen: set[str] = set()
    duplicates: set[str] = set()
    for marker in marker_ids:
        if marker in seen:
            duplicates.add(marker)
        else:
            seen.add(marker)
        cited.append(marker)
    missing = tuple(sorted(set(marker_ids) - declared))
    unused = tuple(sorted(declared - set(marker_ids)))
    return CitationReport(
        cited=tuple(cited),
        missing_declared=missing,
        unused_declared=unused,
        duplicate_markers=tuple(sorted(duplicates)),
        duplicate_references=duplicate_references,
    )


def extract_markers(text: str) -> tuple[str, ...]:
    """يعيد معرفات علامات الاستشهاد بترتيب ظهورها (بلا فحص مراجع)."""
    if not isinstance(text, str):
        raise CitationError("text_invalid", "النص يجب أن يكون نصًا")
    return tuple(_MARKER_RE.findall(text))


def render_validation(report: CitationReport) -> str:
    """يرندر نتيجة الفحص عربيًا بشكل حتمي."""
    if not isinstance(report, CitationReport):
        raise CitationError("report_invalid", "المُرندَر يتطلب CitationReport")
    verdict = "سليم" if report.valid else "غير سليم"
    lines = [
        "فحص الإحالات — الحكم: " + verdict
        + " | مستشهد به: " + str(len(report.cited))
        + " | بلا إعلان: " + str(len(report.missing_declared))
        + " | يتيم: " + str(len(report.unused_declared))
    ]
    for ref_id in report.missing_declared:
        lines.append("! مستشهد به بلا إعلان: " + ref_id)
    for ref_id in report.unused_declared:
        lines.append("! مرجع معلن بلا استشهاد: " + ref_id)
    for ref_id in report.duplicate_references:
        lines.append("! مرجع معلن مرتين: " + ref_id)
    for ref_id in report.duplicate_markers:
        lines.append("! استشهاد متكرر: " + ref_id)
    return "\n".join(lines)


__all__ = [
    "CitationError",
    "Reference",
    "CitationReport",
    "validate_citations",
    "extract_markers",
    "render_validation",
]
