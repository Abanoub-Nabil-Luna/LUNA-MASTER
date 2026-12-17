"""اختبارات مدقّق كتالوج التدقيق: البنية، التوثيق لكل حالة، وانتقالات صادقة."""

import copy

import pytest

from modules.core.luna_audit_catalog_validator import (
    CatalogIssue,
    ValidationReport,
    render_validation_report,
    validate_catalog,
    validate_transition,
)


def _system(number=1, sys_id="alpha", state="partial", **overrides):
    base = {
        "id": sys_id,
        "number": number,
        "implementation_state": state,
        "runtime_connected": False,
        "verified": False,
        "evidence": {
            "code_files": ["modules/core/x.py"],
            "test_files": ["tests/test_x.py"],
        },
        "next_step_ar": "خطوة موثقة",
        "notes_ar": "",
        "missing_components_ar": ["مكون ناقص"],
    }
    base.update(overrides)
    return base


def _catalog(systems=None, version=2):
    return {"version": version, "systems": systems if systems is not None else [_system()]}


# -- تحقق البنية --------------------------------------------------------------

def test_valid_minimal_catalog_passes():
    report = validate_catalog(_catalog())
    assert report.valid and report.issues == ()


def test_top_level_shape_errors():
    # المدقق لا يرمي استثناءات أبدًا: يعيد تقريرًا دائمًا.
    assert validate_catalog("nope").issues[0].code == "catalog_not_object"
    assert validate_catalog({"version": 1}).issues[0].code == "systems_missing"
    report = validate_catalog({"version": True, "systems": [_system()]})
    assert any(i.code == "version_invalid" for i in report.issues)


def test_number_and_id_uniqueness_and_range():
    systems = [_system(number=1, sys_id="a1"), _system(number=1, sys_id="a2"), _system(number=99, sys_id="a3")]
    report = validate_catalog(_catalog(systems))
    codes = [i.code for i in report.issues]
    assert "system_number_duplicate" in codes
    assert "system_number_invalid" in codes
    # معرف مكرر.
    dup_id = validate_catalog(_catalog([_system(number=1, sys_id="same"), _system(number=2, sys_id="same")]))
    assert any(i.code == "system_id_duplicate" for i in dup_id.issues)


def test_state_vocabulary_enforced():
    report = validate_catalog(_catalog([_system(state="magic_state")]))
    assert any(i.code == "state_invalid" for i in report.issues)
    # الأعلام يجب أن تكون منطقية.
    report2 = validate_catalog(_catalog([_system(verified="yes")]))
    assert any(i.code == "flag_not_bool" for i in report2.issues)


def test_partial_requires_documented_gaps_and_next_step():
    report = validate_catalog(_catalog([_system(missing_components_ar=[])]))
    assert any(i.code == "partial_requires_missing_components" for i in report.issues)
    report2 = validate_catalog(_catalog([_system(next_step_ar="   ")]))
    assert any(i.code == "next_step_required" for i in report2.issues)


def test_deprecated_requires_documented_replacement():
    bare = validate_catalog(_catalog([_system(state="deprecated", notes_ar="", missing_components_ar=[])]))
    assert any(i.code == "deprecated_requires_notes" for i in bare.issues)
    no_replacement = validate_catalog(
        _catalog([_system(state="deprecated", notes_ar="أوقفنا الحديث عنه فقط", missing_components_ar=[])])
    )
    assert any(i.code == "deprecated_notes_without_replacement" for i in no_replacement.issues)
    ok = validate_catalog(
        _catalog([_system(state="deprecated", notes_ar="أُدمج (merge): النطاق في النظام #39", missing_components_ar=[])])
    )
    assert ok.valid


def test_verified_complete_requires_test_evidence():
    report = validate_catalog(
        _catalog([_system(state="verified_complete", evidence={"code_files": ["m.py"], "test_files": []})])
    )
    assert any(i.code == "verified_requires_tests" for i in report.issues)


def test_suspect_evidence_paths_flagged():
    report = validate_catalog(
        _catalog([_system(evidence={"code_files": ["/abs/path.py", "../escape.py", "ok.py"], "test_files": ["t.py"]})])
    )
    suspects = [i for i in report.issues if i.code == "evidence_path_suspect"]
    assert len(suspects) == 2


def test_issue_cap_and_deterministic_ordering():
    systems = [_system(number=n, sys_id="s{}".format(n), state="bad-state") for n in range(1, 12)]
    report = validate_catalog(_catalog(systems))
    assert len(report.issues) <= 200
    labels = [i.label() for i in report.issues]
    assert labels == sorted(labels)


# -- انتقالات صادقة ------------------------------------------------------------

def test_transition_clean_upgrade_passes():
    old = _catalog([_system(state="partial")])
    new = _catalog([_system(state="implemented_needs_device_test", missing_components_ar=[])])
    report = validate_transition(old, new)
    assert report.valid and report.issues == ()


def test_transition_forbidden_downgrades():
    old = _catalog([_system(state="verified_complete")])
    new = _catalog([_system(state="partial")])
    report = validate_transition(old, new)
    assert not report.valid
    assert any(i.code == "state_downgrade_forbidden" for i in report.issues)
    # تراجع بدرجة واحدة من needs_device_test ممنوع كذلك.
    old2 = _catalog([_system(state="implemented_needs_device_test")])
    new2 = _catalog([_system(state="specification_only")])
    assert any(i.code == "state_downgrade_forbidden" for i in validate_transition(old2, new2).issues)


def test_transition_removal_and_id_change_rejected():
    old = _catalog([_system(number=1, sys_id="alpha"), _system(number=2, sys_id="beta")])
    new = _catalog([_system(number=1, sys_id="alpha")])
    report = validate_transition(old, new)
    assert any(i.code == "system_removed" for i in report.issues)
    # تغيير المعرف مع بقاء الرقم.
    renamed = _catalog([_system(number=1, sys_id="alpha-renamed"), _system(number=2, sys_id="beta")])
    report2 = validate_transition(old, renamed)
    assert any(i.code == "system_id_changed" for i in report2.issues)


def test_transition_invalid_new_catalog_carries_its_issues():
    old = _catalog([_system(state="partial")])
    new = _catalog([_system(state="partial"), _system(number=1, sys_id="dup")])
    report = validate_transition(old, new)
    assert not report.valid
    assert any(i.code == "system_number_duplicate" for i in report.issues)


def test_transition_invalid_old_reported_explicitly():
    old = "not-a-catalog"
    new = _catalog()
    report = validate_transition(old, new)
    assert not report.valid
    assert any(i.code == "old_catalog_invalid" for i in report.issues)


def test_transition_ignores_new_systems():
    old = _catalog([_system(number=1, sys_id="alpha")])
    new = _catalog([_system(number=1, sys_id="alpha"), _system(number=2, sys_id="beta", state="specification_only", missing_components_ar=[])])
    report = validate_transition(old, new)
    assert report.valid


def test_transition_does_not_mutate_inputs():
    old = _catalog([_system(state="partial")])
    new = _catalog([_system(state="verified_complete")])
    old_copy = copy.deepcopy(old)
    new_copy = copy.deepcopy(new)
    validate_transition(old, new)
    assert old == old_copy and new == new_copy


# -- العرض الحتمي ----------------------------------------------------------------

# -- توسعات حدية (دفعة تكميلية) ------------------------------------------------

def test_full_sixty_system_catalog_passes():
    systems = [
        _system(number=n, sys_id="sys_{}".format(n),
                state="specification_only" if n % 2 else "partial",
                missing_components_ar=["فجوة"] if n % 2 == 0 else [])
        for n in range(1, 61)
    ]
    report = validate_catalog(_catalog(systems))
    assert report.valid
    assert report.issues == ()


def test_over_limit_systems_flagged():
    systems = [_system(number=n, sys_id="s{}".format(n)) for n in range(1, 61)]
    systems.append(_system(number=61, sys_id="extra"))  # رقم خارج المدى أيضًا
    report = validate_catalog(_catalog(systems))
    assert any(i.code == "system_number_invalid" for i in report.issues)


def test_deprecated_exempt_from_next_step_string_check():
    # deprecated بلا next_step_ar إطلاقًا: لا ملاحظة next_step_not_string.
    system = _system(state="deprecated", notes_ar="أُدمج (merge): في #39", missing_components_ar=[])
    del system["next_step_ar"]
    report = validate_catalog(_catalog([system]))
    assert not any(i.code == "next_step_not_string" for i in report.issues)


def test_empty_evidence_lists_pass_but_verified_tests_fail():
    # قوائم أدلة فارغة تُقبل للجزئي، بينما المكتمل يُطالَب باختبارات موثقة.
    system = _system(evidence={"code_files": [], "test_files": []})
    report = validate_catalog(_catalog([system]))
    assert not any(i.code == "evidence_files_invalid" for i in report.issues)
    verified = _system(state="verified_complete", evidence={"code_files": [], "test_files": []})
    report2 = validate_catalog(_catalog([verified]))
    assert any(i.code == "verified_requires_tests" for i in report2.issues)


def test_partial_with_non_string_gap_flagged():
    system = _system(missing_components_ar=["نص", 5])
    report = validate_catalog(_catalog([system]))
    assert any(i.code == "partial_requires_missing_components" for i in report.issues)


def test_render_report_deterministic_arabic():
    report = validate_catalog(_catalog([_system(state="bad")]))
    rendered = render_validation_report(report)
    again = render_validation_report(report)
    assert rendered == again
    assert "تقرير التحقق: غير صالح" in rendered
    assert "حالة غير معروفة" in rendered
    ok_render = render_validation_report(ValidationReport.ok())
    assert ok_render.startswith("تقرير التحقق: صالح")
    with pytest.raises(ValueError):
        render_validation_report("nope")

