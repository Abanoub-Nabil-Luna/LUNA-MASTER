"""اختبارات مولّد المعرّفات: تطبيع عربي، قص نظيف، وتفرّد حتمي."""

import pytest

from modules.core.luna_slug import (
    SlugError,
    SlugRegistry,
    slugify,
)


# -- التحويل ------------------------------------------------------------------

def test_slugify_normalizes_arabic_and_separators():
    assert slugify("مُحَمَّد أحمد!") == "محمد-احمد"
    assert slugify("  تقرير: الحالة/النهائي  ") == "تقرير-الحالة-النهائي"
    assert slugify("A--B___C") == "a-b-c"
    assert slugify("مدرسة") == "مدرسه"


def test_slugify_long_titles_cut_cleanly():
    long_title = "كلمة-فريدة-طويلة " * 10
    slug = slugify(long_title, max_length=30)
    assert len(slug) <= 30
    assert not slug.endswith("-")
    with pytest.raises(SlugError) as too_short:
        slugify("عنوان-كامل-طويل", max_length=2)
    assert too_short.value.code == "max_length_invalid"


def test_slugify_validation_codes():
    with pytest.raises(SlugError) as wrong_type:
        slugify(5)  # type: ignore[arg-type]
    assert wrong_type.value.code == "title_invalid"
    with pytest.raises(SlugError) as empty:
        slugify("!!!???")
    assert empty.value.code == "empty_slug"
    with pytest.raises(SlugError) as bad_limit:
        slugify("نص", max_length=0)
    assert bad_limit.value.code == "max_length_invalid"


# -- التفرّد ------------------------------------------------------------------

def test_registry_dedupes_deterministically():
    registry = SlugRegistry()
    first = registry.issue("تقرير الحالة")
    second = registry.issue("تقرير الحالة")
    third = registry.issue("تقرير الحالة")
    assert (first, second, third) == ("تقرير-الحالة", "تقرير-الحالة-2", "تقرير-الحالة-3")
    assert registry.is_taken(first) and registry.is_taken(third)


def test_release_frees_slug_for_reuse():
    registry = SlugRegistry()
    taken = registry.issue("عنوان")
    assert registry.release(taken) is True
    assert not registry.is_taken(taken)
    assert registry.release(taken) is False
    fresh = registry.issue("عنوان")
    assert fresh == taken          # أُعيد إصداره بعد الإفلات
    with pytest.raises(SlugError) as empty_slug:
        registry.release("")
    assert empty_slug.value.code == "slug_invalid"


def test_issue_rejects_empty_after_slugify():
    registry = SlugRegistry()
    with pytest.raises(SlugError) as empty:
        registry.issue("###")
    assert empty.value.code == "empty_slug"


def test_issue_deterministic_across_registries():
    def build():
        registry = SlugRegistry()
        return [registry.issue("تقرير"), registry.issue("تقرير")]

    assert build() == build()
