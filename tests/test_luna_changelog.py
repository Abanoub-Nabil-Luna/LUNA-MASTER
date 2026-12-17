"""اختبارات سجل التغييرات: معجم أنواع، منع تكرار، وترتيب حتمي."""

import pytest

from modules.core.luna_changelog import (
    KIND_BREAKING,
    KIND_DOCS,
    KIND_FEATURE,
    KIND_FIX,
    ChangeEntry,
    ChangelogBuilder,
    ChangelogError,
    render_changelog,
)


def _entry(kind=KIND_FEATURE, description="إضافة بوابة", version="1.1.0", at_ms=100):
    return ChangeEntry(kind=kind, description=description, version=version, at_ms=at_ms)


# -- التحقق -------------------------------------------------------------------

def test_entry_validation_codes():
    cases = [
        (_entry(kind="mystery"), "kind_invalid"),
        (_entry(description=""), "description_invalid"),
        (_entry(version=""), "version_invalid"),
        (_entry(at_ms=-1), "time_invalid"),
    ]
    for entry, expected in cases:
        with pytest.raises(ChangelogError) as err:
            entry.__post_init__()
        assert err.value.code == expected


def test_exact_duplicate_within_version_rejected():
    builder = ChangelogBuilder()
    builder.add(_entry())
    with pytest.raises(ChangelogError) as err:
        builder.add(_entry(at_ms=200))
    assert err.value.code == "duplicate_entry"
    # نفس الوصف بإصدار آخر مقبول — تكرار الرفع عبر إصدارات حقيقة مشروعة.
    builder.add(_entry(version="1.2.0", at_ms=300))
    assert len(builder) == 2


# -- التجميع ------------------------------------------------------------------

def test_versions_ordered_by_first_appearance():
    builder = ChangelogBuilder()
    builder.add(_entry(version="1.2.0", at_ms=500))
    builder.add(_entry(version="1.1.0", at_ms=100))
    builder.add(_entry(version="1.0.0", at_ms=300))
    assert builder.versions() == ("1.1.0", "1.0.0", "1.2.0")


def test_build_groups_kinds_in_lexical_order():
    builder = ChangelogBuilder()
    builder.add(_entry(kind=KIND_FIX, description="إصلاح ب", version="1.0.0"))
    builder.add(_entry(kind=KIND_FEATURE, description="ميزة أ", version="1.0.0"))
    builder.add(_entry(kind=KIND_DOCS, description="دليل", version="1.0.0"))
    builder.add(_entry(kind=KIND_BREAKING, description="تغيير كسر", version="1.0.0"))
    sections = builder.build()["1.0.0"]
    assert [kind for kind, _descriptions in sections] == [KIND_FEATURE, KIND_FIX, KIND_DOCS, KIND_BREAKING]


def test_descriptions_sorted_within_kind():
    builder = ChangelogBuilder()
    builder.add(_entry(kind=KIND_FIX, description="إصلاح ثانٍ", version="1.0.0"))
    builder.add(_entry(kind=KIND_FIX, description="إصلاح أول", version="1.0.0"))
    section = builder.build()["1.0.0"]
    fix_descriptions = dict(section)[KIND_FIX]
    assert fix_descriptions == ("إصلاح أول", "إصلاح ثانٍ")


# -- العرض الحتمي -------------------------------------------------------------

def test_render_changelog_deterministic_arabic():
    builder = ChangelogBuilder()
    builder.add(_entry(kind=KIND_FEATURE, description="إضافة بوابة أسرار", version="1.1.0", at_ms=100))
    builder.add(_entry(kind=KIND_FIX, description="إصلاح سقف الحجم", version="1.1.0", at_ms=150))
    once = render_changelog(builder)
    assert once == render_changelog(builder)
    assert once.startswith("سجل التغييرات — إصدارات: 1")
    assert "## 1.1.0" in once
    assert "### ميزات (1)\n- إضافة بوابة أسرار" in once
    assert "### إصلاحات (1)\n- إصلاح سقف الحجم" in once
    with pytest.raises(ChangelogError):
        render_changelog("nope")  # type: ignore[arg-type]


def test_render_empty_changelog():
    rendered = render_changelog(ChangelogBuilder())
    assert rendered == "سجل التغييرات — إصدارات: 0"
