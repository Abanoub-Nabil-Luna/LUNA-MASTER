# -*- coding: utf-8 -*-
"""اختبارات مدقق مفاتيح الترجمة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_translation_key_validator.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_translation_key_validator", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BASE = {
    "main.title": "لونا",
    "main.save": "حفظ",
    "settings.network": "الشبكة",
}
EN = {"main.title": "LUNA", "main.save": "Save", "settings.network": "Network"}
FR = {"main.title": "LUNA", "main.save": "Enregistrer"}  # ناقص settings.network
DE = {"main.title": "LUNA", "main.save": "Speichern",
      "settings.network": "Netzwerk", "legacy.key": "alt"}  # زائد


def test_perfect_coverage_ok(mod):
    reports = mod.validate_translations("ar", BASE, {"en": EN})
    assert len(reports) == 1 and reports[0].ok is True
    assert reports[0].language == "en"


def test_missing_keys_detected(mod):
    reports = mod.validate_translations("ar", BASE, {"fr": FR})
    assert reports[0].missing == ("settings.network",)
    assert reports[0].ok is False


def test_extra_keys_detected(mod):
    reports = mod.validate_translations("ar", BASE, {"de": DE})
    assert reports[0].extra == ("legacy.key",)


def test_empty_value_counts_empty_not_missing(mod):
    fr_empty = dict(FR, **{"settings.network": "  "})
    reports = mod.validate_translations("ar", BASE, {"fr": fr_empty})
    assert reports[0].missing == ()
    assert reports[0].empty == ("settings.network",)


def test_reports_sorted_by_language(mod):
    reports = mod.validate_translations("ar", BASE, {"de": DE, "fr": FR, "en": EN})
    assert [r.language for r in reports] == ["de", "en", "fr"]


def test_empty_base_value_reported_first(mod):
    base = dict(BASE, **{"main.save": ""})
    reports = mod.validate_translations("ar", base, {"en": EN})
    assert reports[0].language == "ar"
    assert reports[0].empty == ("main.save",)


def test_invalid_language_codes(mod):
    with pytest.raises(mod.TranslationError):
        mod.validate_translations("ara", BASE, {"en": EN})
    with pytest.raises(mod.TranslationError):
        mod.validate_translations("ar", BASE, {"eng": EN})
    with pytest.raises(mod.TranslationError):
        mod.validate_translations("ar", BASE, {"ar": EN})


def test_invalid_keys_rejected(mod):
    with pytest.raises(mod.TranslationError):
        mod.validate_translations("ar", {"Bad-Key": "x"}, {"en": {}})
    with pytest.raises(mod.TranslationError):
        mod.validate_translations("ar", {"one": "x"}, {"en": {}})  # مقطع واحد فقط


def test_non_mapping_language_file_rejected(mod):
    with pytest.raises(mod.TranslationError):
        mod.validate_translations("ar", BASE, {"en": "ليست خريطة"})


def test_coverage_stats(mod):
    reports = mod.validate_translations("ar", BASE, {"fr": FR, "en": EN})
    stats = mod.coverage_stats(reports)
    assert stats["en"] == {"problems": 0, "ok": True}
    assert stats["fr"] == {"problems": 1, "ok": False}


def test_report_dict_shape(mod):
    payload = mod.validate_translations("ar", BASE, {"fr": FR})[0].to_dict()
    assert set(payload) == {"language", "missing", "extra", "empty", "ok"}
