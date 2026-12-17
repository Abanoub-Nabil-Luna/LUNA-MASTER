"""Audit-catalog validator for LOKY_SYSTEMS_60_AUDIT_AR.json (pure layer).

The 60-system audit catalog is updated in documented batches after merges.
This module adds the missing quality gate for those updates — a pure validator
that never touches the catalog file itself:

- validate_catalog(): structural + semantic rules (allowed states, unique
  numbers 1..60, evidence file lists, required documentation per state).
- validate_transition(): honest state-machine between two catalog versions —
  forbidden downgrades, system removal, and number changes are all rejected.
- render_validation_report(): deterministic Arabic output for PR reviews.

Nothing here reads or writes files: documents are passed in as parsed dicts,
so CI and reviewers can both run the same checks.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Mapping

__all__ = [
    "ALLOWED_STATES",
    "FORBIDDEN_DOWNGRADES",
    "MAX_ISSUES",
    "CatalogIssue",
    "ValidationReport",
    "render_validation_report",
    "validate_catalog",
    "validate_transition",
]

ALLOWED_STATES = frozenset(
    {
        "verified_complete",
        "implemented_needs_device_test",
        "partial",
        "needs_setup",
        "specification_only",
        "blocked",
        "deprecated",
    }
)

# ترتيب النضج لمنع التراجع الصامت: الأدلة لا تتراجع بلا قرار موثق خارج المدقق.
_STATE_RANK = {
    "specification_only": 0,
    "partial": 1,
    "needs_setup": 1,
    "blocked": 1,
    "implemented_needs_device_test": 2,
    "verified_complete": 3,
    "deprecated": 1,
}

# التراجعات المحظورة: من الأعلى إلى الأدنى بدرجة أو أكثر.
FORBIDDEN_DOWNGRADES = frozenset(
    {
        ("verified_complete", "implemented_needs_device_test"),
        ("verified_complete", "partial"),
        ("verified_complete", "needs_setup"),
        ("verified_complete", "blocked"),
        ("verified_complete", "specification_only"),
        ("implemented_needs_device_test", "partial"),
        ("implemented_needs_device_test", "needs_setup"),
        ("implemented_needs_device_test", "blocked"),
        ("implemented_needs_device_test", "specification_only"),
    }
)

MAX_SYSTEMS = 60
MAX_ISSUES = 200

_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_]{2,63}$")
_PY_RE = re.compile(r"\.py$")


@dataclass(frozen=True)
class CatalogIssue:
    """ملاحظة تدقيق واحدة: رمز، موقع، وتفصيل — قابلة للفحص والفرز."""

    code: str
    location: str
    detail: str = ""

    def label(self) -> str:
        return "{} @ {}{}".format(self.code, self.location, (": " + self.detail) if self.detail else "")


@dataclass(frozen=True)
class ValidationReport:
    """تقرير مجمّد: صالح/غير صالح مع ملاحظات مرتبة حتميًا."""

    valid: bool
    issues: "tuple[CatalogIssue, ...]" = ()

    @classmethod
    def ok(cls) -> "ValidationReport":
        return cls(valid=True, issues=())


def _issue(code: str, location: str, detail: str = "") -> CatalogIssue:
    return CatalogIssue(code=code, location=location, detail=detail[:160])


def _is_str_list(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(x, str) and x for x in value)


def validate_catalog(document: Any) -> ValidationReport:
    """تحقق البنية والدلالة — يعيد كل الملاحظات حتى سقف MAX_ISSUES."""
    issues: "list[CatalogIssue]" = []

    def add(issue: CatalogIssue) -> None:
        if len(issues) < MAX_ISSUES:
            issues.append(issue)

    if not isinstance(document, Mapping):
        return ValidationReport(valid=False, issues=(_issue("catalog_not_object", "$"),))
    version = document.get("version")
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        add(_issue("version_invalid", "$.version"))
    systems = document.get("systems")
    if not isinstance(systems, list) or not systems:
        return ValidationReport(valid=False, issues=(_issue("systems_missing", "$.systems"),))
    if len(systems) > MAX_SYSTEMS:
        add(_issue("systems_over_limit", "$.systems", str(len(systems))))

    seen_numbers: "dict[int, str]" = {}
    seen_ids: "dict[str, int]" = {}

    for index, system in enumerate(systems):
        location = "$.systems[{}]".format(index)
        if not isinstance(system, Mapping):
            add(_issue("system_not_object", location))
            continue
        sys_id = system.get("id")
        if not isinstance(sys_id, str) or not _ID_RE.match(sys_id):
            add(_issue("system_id_invalid", location + ".id", str(sys_id)[:40]))
            sys_id = None
        number = system.get("number")
        if isinstance(number, bool) or not isinstance(number, int) or not 1 <= number <= MAX_SYSTEMS:
            add(_issue("system_number_invalid", location + ".number", str(number)[:20]))
        else:
            if number in seen_numbers:
                add(_issue("system_number_duplicate", location + ".number", "مع #{}".format(seen_numbers[number])))
            else:
                seen_numbers[number] = str(sys_id) if sys_id else "?"
            if sys_id is not None:
                if sys_id in seen_ids:
                    add(_issue("system_id_duplicate", location + ".id", "#{}".format(seen_ids[sys_id])))
                else:
                    seen_ids[sys_id] = number

        state = system.get("implementation_state")
        if state not in ALLOWED_STATES:
            add(_issue("state_invalid", location + ".implementation_state", str(state)[:30]))
            state = None

        for flag in ("runtime_connected", "verified"):
            value = system.get(flag)
            if not isinstance(value, bool):
                add(_issue("flag_not_bool", location + "." + flag))

        evidence = system.get("evidence")
        if not isinstance(evidence, Mapping):
            add(_issue("evidence_missing", location + ".evidence"))
        else:
            for key in ("code_files", "test_files"):
                files = evidence.get(key)
                if not _is_str_list(files):
                    add(_issue("evidence_files_invalid", location + ".evidence." + key))
                else:
                    for path in files:
                        if not _PY_RE.search(path) or path.startswith("/") or ".." in path:
                            add(_issue("evidence_path_suspect", location + ".evidence." + key, path[:80]))

        notes = system.get("notes_ar")
        next_step = system.get("next_step_ar")
        missing = system.get("missing_components_ar")

        if state == "partial":
            # الجزئي يلزمه توثيق المكونات الناقصة.
            if not _is_str_list(missing) or not missing:
                add(_issue("partial_requires_missing_components", location + ".missing_components_ar"))
            if not isinstance(next_step, str) or not next_step.strip():
                add(_issue("next_step_required", location + ".next_step_ar"))
        if state in ("needs_setup", "blocked"):
            if not isinstance(next_step, str) or not next_step.strip():
                add(_issue("next_step_required", location + ".next_step_ar"))
        if state == "deprecated":
            # الإهمال يتطلب قرارًا موثقًا بديلًا/دمجًا — نص عربي في notes_ar.
            if not isinstance(notes, str) or not notes.strip():
                add(_issue("deprecated_requires_notes", location + ".notes_ar"))
            elif not ("أُدمج" in notes or "بديل" in notes or "merge" in notes):
                add(_issue("deprecated_notes_without_replacement", location + ".notes_ar"))
        if state == "verified_complete":
            # المكتمل يلزمه اختبارات موثقة في الأدلة.
            if isinstance(evidence, Mapping):
                tests = evidence.get("test_files")
                if not _is_str_list(tests) or not tests:
                    add(_issue("verified_requires_tests", location + ".evidence.test_files"))

        # الأنظمة غير المكتملة: next_step موجود في السجل الفعلي للجميع — نتحقق إن وُجد حقلًا.
        if "next_step_ar" in system and state != "deprecated":
            if not isinstance(system.get("next_step_ar"), str):
                add(_issue("next_step_not_string", location + ".next_step_ar"))

    valid = not issues
    issues_sorted = tuple(sorted(issues, key=lambda i: (i.location, i.code, i.detail)))
    return ValidationReport(valid=valid, issues=issues_sorted)


def validate_transition(old: Any, new: Any) -> ValidationReport:
    """تحقق انتقال صادق بين نسختين للكتالوج — لا تراجع ولا حذف ولا تغيير أرقام."""
    issues: "list[CatalogIssue]" = []

    def add(issue: CatalogIssue) -> None:
        if len(issues) < MAX_ISSUES:
            issues.append(issue)

    old_report = validate_catalog(old)
    new_report = validate_catalog(new)
    issues.extend(new_report.issues)
    if not old_report.valid:
        add(_issue("old_catalog_invalid", "$", "صحّح النسخة السابقة أولًا"))
        return ValidationReport(valid=False, issues=tuple(sorted(issues, key=lambda i: (i.location, i.code))))

    if not isinstance(old, Mapping) or not isinstance(new, Mapping):
        return ValidationReport(valid=False, issues=tuple(issues))

    old_by_number: "dict[int, Mapping[str, Any]]" = {}
    for system in old.get("systems", []):
        if isinstance(system, Mapping) and isinstance(system.get("number"), int):
            old_by_number[system["number"]] = system
    new_by_number: "dict[int, Mapping[str, Any]]" = {}
    for system in new.get("systems", []):
        if isinstance(system, Mapping) and isinstance(system.get("number"), int):
            new_by_number[system["number"]] = system

    # الحذف ممنوع: أنظمة موجودة سابقًا يجب أن تبقى.
    for number in sorted(set(old_by_number) - set(new_by_number)):
        add(_issue("system_removed", "$.systems[#{}]".format(number)))

    for number in sorted(set(old_by_number) & set(new_by_number)):
        old_system = old_by_number[number]
        new_system = new_by_number[number]
        location = "$.systems[#{}]".format(number)
        if old_system.get("id") != new_system.get("id"):
            add(_issue("system_id_changed", location + ".id", "{} -> {}".format(old_system.get("id"), new_system.get("id"))))
        old_state = old_system.get("implementation_state")
        new_state = new_system.get("implementation_state")
        if old_state in ALLOWED_STATES and new_state in ALLOWED_STATES and old_state != new_state:
            if (old_state, new_state) in FORBIDDEN_DOWNGRADES:
                add(_issue("state_downgrade_forbidden", location + ".implementation_state", "{} -> {}".format(old_state, new_state)))

    valid = not issues
    return ValidationReport(valid=valid, issues=tuple(sorted(issues, key=lambda i: (i.location, i.code, i.detail))))


# -- العرض النصي الحتمي ---------------------------------------------------

_ISSUE_AR: "dict[str, str]" = {
    "catalog_not_object": "الكتالوج ليس كائنًا",
    "version_invalid": "إصدار غير صالح",
    "systems_missing": "قائمة الأنظمة مفقودة",
    "systems_over_limit": "عدد الأنظمة فوق الستين",
    "system_not_object": "نظام ليس كائنًا",
    "system_id_invalid": "معرف غير صالح",
    "system_number_invalid": "رقم خارج المدى",
    "system_number_duplicate": "رقم مكرر",
    "system_id_duplicate": "معرف مكرر",
    "state_invalid": "حالة غير معروفة",
    "flag_not_bool": "علم غير منطقي",
    "evidence_missing": "الأدلة مفقودة",
    "evidence_files_invalid": "قائمة ملفات أدلة غير صالحة",
    "evidence_path_suspect": "مسار أدلة مريب",
    "partial_requires_missing_components": "الجزئي بلا مكونات ناقصة موثقة",
    "next_step_required": "الخطوة التالية مطلوبة",
    "next_step_not_string": "الخطوة التالية ليست نصًا",
    "deprecated_requires_notes": "المهمل بلا قرار موثق",
    "deprecated_notes_without_replacement": "الإهمال بلا ذكر دمج أو بديل",
    "verified_requires_tests": "المكتمل بلا اختبارات موثقة",
    "old_catalog_invalid": "النسخة السابقة غير صالحة",
    "system_removed": "نظام محذوف",
    "system_id_changed": "المعرف تغير",
    "state_downgrade_forbidden": "تراجع حالة محظور",
}


def render_validation_report(report: Any) -> str:
    """عرض عربي حتمي لتقرير التحقق — للمراجعات والسجلات فقط، بلا أي I/O."""
    if not isinstance(report, ValidationReport):
        raise ValueError("report_not_object")
    header = "تقرير التحقق: {}".format("صالح" if report.valid else "غير صالح")
    lines = [header, "الملاحظات: {}".format(len(report.issues))]
    for issue in report.issues:
        label = _ISSUE_AR.get(issue.code, issue.code)
        lines.append("- {} [{}] {}".format(label, issue.code, issue.location))
    return "\n".join(lines)

