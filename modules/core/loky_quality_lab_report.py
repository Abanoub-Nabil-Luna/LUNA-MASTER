# -*- coding: utf-8 -*-
"""تقرير مختبر الجودة (النظام 30b) — تجميع تقارير النظم في حكم مختبر.

مختبر الجودة يشغّل مجموعات فحص ويجمع نتائجها المتفرقة؛ هذا التجميعي
يحوّل تقارير الوحدات إلى حكم مختبر واحد: تعارضات تُرفع، أدلة تُدوَّن،
وحالة نهائية (pass/warn/fail) بقواعد معلنة — بلا I/O وبلا ساعة.

العقد:
- تقرير وحدة: {module, checks: [{name, status, detail?}]}، status ∈ {pass, warn, fail}.
- الحالة: أي fail ⇒ fail؛ وإلا أي warn ⇒ warn؛ وإلا pass.
- التعارض: اسم فحص واحد بحالتين مختلفتين عبر الوحدات ⇒ تجميعي فاشل.
- الترتيب حتمي: الوحدات بترتيب الإدخال، الفحوص بترتيبها الداخلي.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

__all__ = ["LabReportError", "LabReport", "compile_lab_report", "lab_verdict"]

VALID_STATUSES = ("pass", "warn", "fail")


class LabReportError(ValueError):
    """تقرير مختبر غير صالح — رسائل عربية صريحة."""


@dataclass(frozen=True)
class LabReport:
    """حكم مختبر مجمّع: حالة نهائية + أدلة + تعارضات إن وُجدت."""

    verdict: str
    module_count: int
    check_count: int
    failed: tuple
    warned: tuple
    conflicts: tuple

    def to_dict(self) -> dict:
        return {
            "verdict": self.verdict,
            "module_count": self.module_count,
            "check_count": self.check_count,
            "failed": list(self.failed),
            "warned": list(self.warned),
            "conflicts": list(self.conflicts),
        }


def _validate_module_report(report: Mapping, index: int) -> tuple:
    name = str(report.get("module", "")).strip()
    if not name:
        raise LabReportError(f"تقرير {index} بلا اسم وحدة")
    checks = report.get("checks")
    if not isinstance(checks, (list, tuple)):
        raise LabReportError(f"وحدة {name} بلا فحوص")
    validated: list = []
    for position, check in enumerate(checks):
        if not isinstance(check, Mapping):
            raise LabReportError(f"وحدة {name}: فحص {position} ليس خريطة")
        check_name = str(check.get("name", "")).strip()
        if not check_name:
            raise LabReportError(f"وحدة {name}: فحص {position} بلا اسم")
        status = str(check.get("status", "")).strip().lower()
        if status not in VALID_STATUSES:
            raise LabReportError(f"وحدة {name}: فحص {check_name} بحالة غير معروفة: {status!r}")
        validated.append((check_name, status, str(check.get("detail", ""))))
    return (name, tuple(validated))


def compile_lab_report(module_reports: Iterable) -> LabReport:
    """يجمع تقارير الوحدات في حكم واحد — التعارضات تُرفع ولا تُكتم."""
    validated: list = []
    for index, report in enumerate(module_reports):
        if not isinstance(report, Mapping):
            raise LabReportError(f"عنصر {index} ليس تقرير وحدة")
        validated.append(_validate_module_report(report, index))

    status_by_check: dict = {}
    conflicts: list = []
    failed: list = []
    warned: list = []
    total_checks = 0

    for module_name, checks in validated:
        for check_name, status, detail in checks:
            total_checks += 1
            evidence = f"{module_name}.{check_name}"
            if status == "fail":
                failed.append(evidence)
            elif status == "warn":
                warned.append(evidence)
            previous = status_by_check.get(check_name)
            if previous is not None and previous != status:
                conflict = f"{check_name}: {previous} ثم {status}"
                if conflict not in conflicts:
                    conflicts.append(conflict)
            status_by_check[check_name] = status

    if conflicts:
        verdict = "fail"
    elif failed:
        verdict = "fail"
    elif warned:
        verdict = "warn"
    else:
        verdict = "pass"
    return LabReport(
        verdict=verdict,
        module_count=len(validated),
        check_count=total_checks,
        failed=tuple(failed),
        warned=tuple(warned),
        conflicts=tuple(conflicts),
    )


def lab_verdict(report: LabReport) -> str:
    """الحالة النهائية — حارس ضد نوع غريب (بلا صمت)."""
    if not isinstance(report, LabReport):
        raise LabReportError("الوسيط ليس تقرير مختبر")
    return report.verdict
