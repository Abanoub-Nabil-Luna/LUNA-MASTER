"""اختبارات أمان مسارات الكتابة: هروب، محجوز، امتدادات، واقتراح."""

import pytest

from modules.core.luna_path_safety import (
    PathCheck,
    PathSafetyError,
    SafetyPolicy,
    check_or_suggest,
    check_path,
    normalize_suggestion,
    render_check,
)


# -- الفحص --------------------------------------------------------------------

def test_accepts_clean_relative_paths_and_normalizes():
    check = check_path("docs/reports/تقرير.md")
    assert check.ok and check.normalized == "docs/reports/تقرير.md"
    windows = check_path("docs\\reports\\تقرير.md")
    assert windows.ok and windows.normalized == "docs/reports/تقرير.md"


def test_rejection_codes_are_exact():
    cases = [
        ("", "path_empty"),
        ("   ", "path_empty"),
        ("/abs/path.md", "absolute_path"),
        ("C:/temp/x.md", "absolute_path"),
        ("a/../b.md", "traversal"),
        ("a/CON.txt", "reserved_name"),
        ("report.docx", "extension_not_allowed"),
        ("a/b..c.md", "multiple_dots"),
        ("س" * 241, "path_too_long"),
        ("bad\x01name.md", "control_chars"),
    ]
    for raw, expected in cases:
        check = check_path(raw)
        assert not check.ok
        assert check.rejection_code == expected


def test_reserved_name_detection_windows_family():
    assert check_path("con.md").rejection_code == "reserved_name"
    assert check_path("com1.txt").rejection_code == "reserved_name"
    # اسم عادي يحتوي الحرفية داخل كلمة أطول مقبول.
    assert check_path("constant.md").ok


def test_custom_policy_allows_more_extensions():
    policy = SafetyPolicy(allowed_extensions=frozenset({".yaml"}))
    assert check_path("configs/app.yaml", policy).ok
    assert check_path("notes/app.md", policy).rejection_code == "extension_not_allowed"


def test_policy_validation():
    with pytest.raises(PathSafetyError) as empty_ext:
        SafetyPolicy(allowed_extensions=frozenset())
    assert empty_ext.value.code == "extensions_invalid"
    with pytest.raises(PathSafetyError) as bad_ext:
        SafetyPolicy(allowed_extensions=frozenset({"md"}))
    assert bad_ext.value.code == "extensions_invalid"


# -- الاقتراح -----------------------------------------------------------------

def test_normalize_suggestion_cleans_unsafe_chars():
    assert normalize_suggestion("re<>ports:/final?.md") == "re__ports__final_.md"
    assert normalize_suggestion("a/./b/") == "a/b"
    assert normalize_suggestion("...") == "_"


def test_check_or_suggest_only_passes_same_rules():
    result = check_or_suggest("re:ports/تقرير.md")
    assert not result.ok
    assert result.suggestion == "re_ports/تقرير.md"
    # اقتراح لا ينقذ الهروب أو المطلق — يُرفض بلا اقتراح قابل.
    traversal = check_or_suggest("../secret.md")
    assert not traversal.ok and traversal.rejection_code == "traversal"


# -- العرض الحتمي -------------------------------------------------------------

def test_render_check_deterministic_arabic():
    good = render_check("docs/a.md", check_path("docs/a.md"))
    assert good == "فحص المسار — مقبول: docs/a.md"
    bad_check = check_or_suggest("re:ports/x.md")
    once = render_check("re:ports/x.md", bad_check)
    assert once == render_check("re:ports/x.md", bad_check)
    assert once.startswith("فحص المسار — مرفوض: re:ports/x.md (")
    assert "اقتراح: " in once
    with pytest.raises(PathSafetyError):
        render_check("x", "nope")  # type: ignore[arg-type]
