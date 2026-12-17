# -*- coding: utf-8 -*-
"""اختبارات مطابقة المسرد — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_glossary_matcher.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_glossary_matcher", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def term(official="خادم", synonyms=(), forbidden=("سيرفر",)):
    return mod.GlossaryTerm(official=official, synonyms=synonyms, forbidden=forbidden)


def test_forbidden_word_detected_with_position(mod):
    glossary = mod.Glossary([term()])
    violations = glossary.find_violations("وصّل السيرفر بالشبكة")
    assert len(violations) == 1
    assert violations[0]["term"] == "خادم"
    assert violations[0]["forbidden"] == "سيرفر"
    assert violations[0]["position"] == "وصّل ".__len__()


def test_case_insensitive_latin(mod):
    glossary = mod.Glossary([mod.GlossaryTerm("قاعدة بيانات", forbidden=("داتابيز", "Database"))])
    violations = glossary.find_violations("استعلام DATABASE بطيء")
    assert len(violations) == 1 and violations[0]["forbidden"] == "Database"


def test_multiple_terms_sorted_by_position(mod):
    glossary = mod.Glossary([
        term(official="عميل", forbidden=("كلينت",)),
        term(official="خادم", forbidden=("سيرفر",)),
    ])
    violations = glossary.find_violations("السيرفر يخدم الكلينت")
    assert [v["term"] for v in violations] == ["خادم", "عميل"]


def test_clean_text_no_violations(mod):
    glossary = mod.Glossary([term()])
    assert glossary.find_violations("الخادم يعمل بكفاءة") == []


def test_suggestions_map(mod):
    glossary = mod.Glossary([
        term(official="خادم", forbidden=("سيرفر",)),
        term(official="عميل", forbidden=("كلينت", "تطبيق المستخدم")),
    ])
    suggestions = glossary.suggest("سيرفر وكلينت وتطبيق المستخدم")
    assert suggestions == {"سيرفر": "خادم", "كلينت": "عميل", "تطبيق المستخدم": "عميل"}


def test_term_validation(mod):
    with pytest.raises(mod.GlossaryError):
        mod.GlossaryTerm(official="")
    with pytest.raises(mod.GlossaryError):
        mod.GlossaryTerm(official="خادم", synonyms=("خادم",))
    with pytest.raises(mod.GlossaryError):
        mod.GlossaryTerm(official="خادم", forbidden=("خادم",))
    with pytest.raises(mod.GlossaryError):
        mod.GlossaryTerm(official="خادم", synonyms=("سيرفر",), forbidden=("سيرفر",))
    with pytest.raises(mod.GlossaryError):
        mod.GlossaryTerm(official="خادم", forbidden=("س", "س"))


def test_glossary_duplicate_rejected(mod):
    glossary = mod.Glossary([term()])
    with pytest.raises(mod.GlossaryError):
        glossary.register(term())
    with pytest.raises(mod.GlossaryError):
        glossary.register({"official": "خادم"})


def test_free_function_and_count(mod):
    violations = mod.find_violations([term()], "سيرفر")
    assert len(violations) == 1
    glossary = mod.Glossary([term(), term(official="عميل", forbidden=())])
    assert glossary.term_count() == 2


def test_non_string_text_rejected(mod):
    with pytest.raises(mod.GlossaryError):
        mod.Glossary([term()]).find_violations(123)
