"""اختبارات معجم المصطلحات: تسجيل بلا تصادم وترجمة حتمية."""

import pytest

from modules.core.luna_glossary import (
    Glossary,
    GlossaryError,
    GlossaryTerm,
    render_glossary,
)


def _term(canonical="الوكيل الذكي", variants=("الوكيل الذكى", "وكيل-ذكي")):
    return GlossaryTerm(canonical=canonical, variants=tuple(variants))


# -- التسجيل ------------------------------------------------------------------

def test_register_and_canonicalize():
    glossary = Glossary()
    glossary.register(_term())
    assert glossary.canonicalize("الوكيل الذكي") == "الوكيل الذكي"
    assert glossary.canonicalize("الوكيل الذكى") == "الوكيل الذكي"
    assert glossary.canonicalize("وكيل-ذكي") == "الوكيل الذكي"
    assert glossary.canonicalize("مجهول") is None
    assert len(glossary) == 1


def test_registration_validation_codes():
    glossary = Glossary()
    glossary.register(_term())
    cases = [
        (_term(), "canonical_duplicate"),
        (GlossaryTerm(canonical="آخر", variants=("الوكيل الذكى",)), "variant_collision"),
        (GlossaryTerm(canonical="الوكيل الذكي", variants=("بديل",)), "canonical_duplicate"),
        (GlossaryTerm(canonical="مصطلح", variants=("مصطلح",)), "variant_equals_canonical"),
        (GlossaryTerm(canonical="مصطلح", variants=("ب", "ب")), "variant_duplicate"),
    ]
    for term, expected in cases:
        with pytest.raises(GlossaryError) as err:
            glossary.register(term)
        assert err.value.code == expected


def test_term_field_validation():
    with pytest.raises(GlossaryError) as empty:
        GlossaryTerm(canonical="  ")
    assert empty.value.code == "canonical_invalid"
    with pytest.raises(GlossaryError) as long_term:
        GlossaryTerm(canonical="س" * 61)
    assert long_term.value.code == "canonical_invalid"
    with pytest.raises(GlossaryError) as wrong_type:
        GlossaryTerm(canonical="م", variants="نص")  # type: ignore[arg-type]
    assert wrong_type.value.code == "variants_invalid"


# -- الترجمة داخل النص ---------------------------------------------------------

def test_canonicalize_text_replaces_whole_words_only():
    glossary = Glossary()
    glossary.register(_term())
    replaced = glossary.canonicalize_text("شغّل الوكيل الذكى الآن، وليس وكيل-ذكي الغير مكتمل")
    assert "الوكيل الذكي الآن" in replaced
    assert "الوكيل الذكي الغير" in replaced
    # الكلمة الجزئية لا تُستبدل (مطابقة كاملة فقط).
    partial = glossary.canonicalize_text("وكيل-ذكيّة")
    assert partial == "وكيل-ذكيّة"
    with pytest.raises(GlossaryError):
        glossary.canonicalize_text(5)  # type: ignore[arg-type]


def test_unknown_words_pass_through():
    glossary = Glossary()
    glossary.register(_term())
    assert glossary.canonicalize_text("لا تغيير هنا") == "لا تغيير هنا"


# -- العرض الحتمي -------------------------------------------------------------

def test_entries_sorted_and_render_deterministic():
    glossary = Glossary()
    glossary.register(_term(canonical="مصطلح-ب"))
    glossary.register(_term(canonical="مصطلح-أ", variants=()))
    entries = glossary.entries()
    assert [term.canonical for term in entries] == ["مصطلح-أ", "مصطلح-ب"]
    once = render_glossary(glossary)
    assert once == render_glossary(glossary)
    assert once.startswith("المعجم — مصطلحات: 2")
    assert "- مصطلح-ب ← الوكيل الذكى, وكيل-ذكي" in once
    assert "- مصطلح-أ" in once
    with pytest.raises(GlossaryError):
        render_glossary("nope")  # type: ignore[arg-type]
