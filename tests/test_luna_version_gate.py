"""اختبارات بوابة الإصدارات: تحليل، مقارنة مواصفة، وقيود ^ و~."""

import pytest

from modules.core.luna_version_gate import (
    Version,
    VersionGateError,
    compare,
    parse_version,
    render_gate,
    satisfies,
)


# -- التحليل ------------------------------------------------------------------

def test_parse_simple_and_prerelease():
    version = parse_version("1.2.3")
    assert (version.major, version.minor, version.patch) == (1, 2, 3)
    assert version.stable
    pre = parse_version("2.0.0-alpha.1.beta")
    assert pre.prerelease == ("alpha", "1", "beta")
    assert not pre.stable


def test_parse_error_codes():
    cases = [
        ("", "version_invalid"),
        ("1.2", "version_structure"),
        ("01.2.3", "version_numeric"),
        ("1.2.x", "version_numeric"),
        ("1.2.3.4", "version_structure"),
        ("1.2.3-", "prerelease_empty"),
        ("1.2.3-alpha..1", "prerelease_empty"),
        ("1.2.3-alpha+build.7", "build_metadata_unsupported"),
        ("9999999.0.0", "version_range"),
    ]
    for text, expected in cases:
        with pytest.raises(VersionGateError) as err:
            parse_version(text)
        assert err.value.code == expected


# -- المقارنة حسب المواصفة -----------------------------------------------------

def test_compare_core_precedence():
    assert compare(parse_version("1.0.0"), parse_version("2.0.0")) == -1
    assert compare(parse_version("2.1.0"), parse_version("2.0.9")) == 1
    assert compare(parse_version("2.0.0"), parse_version("2.0.0")) == 0


def test_compare_prerelease_rules():
    stable = parse_version("1.0.0")
    alpha = parse_version("1.0.0-alpha")
    assert compare(stable, alpha) == 1           # المستقرة تتفوق على المسبقة
    assert compare(parse_version("1.0.0-alpha"), parse_version("1.0.0-alpha.1")) == -1
    assert compare(parse_version("1.0.0-alpha.1"), parse_version("1.0.0-alpha.beta")) == -1  # رقمي < نصي
    assert compare(parse_version("1.0.0-beta"), parse_version("1.0.0-alpha")) == 1
    assert compare(parse_version("1.0.0-alpha"), parse_version("1.0.0-alpha")) == 0
    # المجموعة الأقصر تخسر عند تساوي البادئة.
    assert compare(parse_version("1.0.0-alpha"), parse_version("1.0.0-alpha.0")) == -1


# -- القيود -------------------------------------------------------------------

def test_comparison_operators():
    version = parse_version("2.5.0")
    assert satisfies(version, ">=2.0.0")
    assert satisfies(version, "<3.0.0")
    assert satisfies(version, "==2.5.0")
    assert satisfies(version, "!=2.4.9")
    assert not satisfies(version, ">2.5.0")
    assert not satisfies(version, "<=2.4.9")


def test_caret_and_tilde_rules():
    # ^: يثبّت الرقم الرئيسي (أو الثانوي حين يكون الرئيسي صفرًا).
    assert satisfies(parse_version("1.9.9"), "^1.2.3")
    assert not satisfies(parse_version("2.0.0"), "^1.2.3")
    assert not satisfies(parse_version("1.2.2"), "^1.2.3")
    assert satisfies(parse_version("0.5.9"), "^0.5.1")
    assert not satisfies(parse_version("0.6.0"), "^0.5.1")
    # ~: يثبّت الرئيسي والثانوي ويسمح بالرقعي.
    assert satisfies(parse_version("1.2.9"), "~1.2.3")
    assert not satisfies(parse_version("1.3.0"), "~1.2.3")
    assert not satisfies(parse_version("1.2.2"), "~1.2.3")


def test_conjunction_and_constraint_errors():
    assert satisfies(parse_version("2.5.0"), ">=2.0.0,<3.0.0")
    assert not satisfies(parse_version("3.1.0"), ">=2.0.0,<3.0.0")
    with pytest.raises(VersionGateError) as bad_op:
        satisfies(parse_version("1.0.0"), "=1.0.0")
    assert bad_op.value.code == "constraint_invalid"
    with pytest.raises(VersionGateError) as empty:
        satisfies(parse_version("1.0.0"), "   ")
    assert empty.value.code == "constraint_invalid"


# -- العرض الحتمي -------------------------------------------------------------

def test_render_gate_deterministic_arabic():
    version = parse_version("1.4.0")
    once = render_gate(version, "^1.2.0")
    assert once == render_gate(version, "^1.2.0")
    assert once == "بوابة الإصدار — 1.4.0 مقابل (^1.2.0): مقبول"
    rejected = render_gate(parse_version("2.0.0"), "^1.2.0")
    assert rejected.endswith("مرفوض")
    assert str(version) == "1.4.0"
    with pytest.raises(VersionGateError):
        render_gate("nope", "^1.0.0")  # type: ignore[arg-type]
