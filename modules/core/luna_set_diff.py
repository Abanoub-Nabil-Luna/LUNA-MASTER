"""Set-diff reporting: added, removed, kept, with exact change ratios (pure).

Compares two sets of identifiers the way honest audits need: من أُضيف ومن
حُذف ومن بقي، بنسب تغير محسوبة كسور مختزلة لا نسب مقربة خفية — والتكرارات
داخل المدخل تُرفض صراحةً لأنها تجعل الأعداد كاذبة. كل شيء حتمي.

Design:
- diff_sets(before, after): أزواج مرتبة (أضيف/حذف/بقي) + الأعداد؛
- change_ratio: (التغير الفعلي) / (حجم الاتحاد) كسر مختزل؛
- jaccard: تشابه المجموعتين كسر مختزل؛
- ValidationError: مدخل مكرر أو نوع خاطئ برمز واضح؛
- render_set_diff: عرض عربي حتمي.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

# حدود صارمة.
_MAX_SET = 5_000
_MAX_ID = 200


class SetDiffError(ValueError):
    """خطأ مقارنة المجموعات: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _validated_ids(values: list[str], code: str) -> set[str]:
    if not isinstance(values, list):
        raise SetDiffError(code, "المدخل قائمة معرفات نصية")
    if len(values) > _MAX_SET:
        raise SetDiffError("too_many_ids", "عدد المعرفات يتجاوز السقف: " + str(_MAX_SET))
    seen: set[str] = set()
    for value in values:
        if not isinstance(value, str) or not value.strip() or len(value) > _MAX_ID:
            raise SetDiffError(code, "كل معرف نص غير فارغ ضمن السقف: " + str(_MAX_ID))
        if value in seen:
            raise SetDiffError("duplicate_id", "معرف مكرر داخل المدخل: " + value)
        seen.add(value)
    return seen


@dataclass(frozen=True)
class SetDiffReport:
    """تقرير فرق مجموعتين: قوائم مرتبة وأعداد دقيقة."""

    added: tuple[str, ...]
    removed: tuple[str, ...]
    kept: tuple[str, ...]

    @property
    def changed_count(self) -> int:
        return len(self.added) + len(self.removed)


def _reduce(numerator: int, denominator: int) -> tuple[int, int]:
    if denominator == 0:
        return (0, 1)
    common = math.gcd(numerator, denominator) or 1
    return (numerator // common, denominator // common)


def diff_sets(before: list[str], after: list[str]) -> SetDiffReport:
    """يقارن مجموعتي معرفات ويعيد فروقًا مرتبة حتميًا."""
    before_set = _validated_ids(before, "before_invalid")
    after_set = _validated_ids(after, "after_invalid")
    return SetDiffReport(
        added=tuple(sorted(after_set - before_set)),
        removed=tuple(sorted(before_set - after_set)),
        kept=tuple(sorted(before_set & after_set)),
    )


def change_ratio(report: SetDiffReport) -> tuple[int, int]:
    """نسبة التغير: التغير الفعلي على حجم الاتحاد، كسر مختزل."""
    if not isinstance(report, SetDiffReport):
        raise SetDiffError("report_invalid", "النسبة تتطلب SetDiffReport")
    union = len(set(report.added) | set(report.removed) | set(report.kept))
    return _reduce(report.changed_count, union)


def jaccard(report: SetDiffReport) -> tuple[int, int]:
    """تشابه جاكارد كسر مختزل: المشترك على الاتحاد."""
    if not isinstance(report, SetDiffReport):
        raise SetDiffError("report_invalid", "التشابه يتطلب SetDiffReport")
    union = len(set(report.added) | set(report.removed) | set(report.kept))
    return _reduce(len(report.kept), union)


def render_set_diff(report: SetDiffReport, label: str = "المجموعة") -> str:
    """يرندر الفرق عربيًا بشكل حتمي."""
    if not isinstance(report, SetDiffReport):
        raise SetDiffError("report_invalid", "المُرندَر يتطلب SetDiffReport")
    if not isinstance(label, str) or not label.strip():
        raise SetDiffError("label_invalid", "التسمية نص غير فارغ")
    changed_num, changed_den = change_ratio(report)
    lines = [
        label + " — أضيف: " + str(len(report.added))
        + " | حُذف: " + str(len(report.removed))
        + " | بقي: " + str(len(report.kept))
        + " | التغير: " + str(changed_num) + "/" + str(changed_den)
    ]
    for item in report.added:
        lines.append("+ " + item)
    for item in report.removed:
        lines.append("- " + item)
    return "\n".join(lines)


__all__ = [
    "SetDiffError",
    "SetDiffReport",
    "diff_sets",
    "change_ratio",
    "jaccard",
    "render_set_diff",
]
