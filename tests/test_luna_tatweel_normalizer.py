# -*- coding: utf-8 -*-
"""اختبارات تطبيع التطويل العربي (luna_tatweel_normalizer) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_tatweel_normalizer.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_tatweel_normalizer", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_remove_tatweel_basic(mod):
    assert mod.remove_tatweel("رائــــع") == "رائع"


def test_remove_tatweel_keeps_other_letters(mod):
    assert mod.remove_tatweel("لونا") == "لونا"


def test_remove_tatweel_empty(mod):
    assert mod.remove_tatweel("") == ""


def test_remove_tatweel_only_tatweel(mod):
    assert mod.remove_tatweel("ـــــ") == ""


def test_tatweel_stats_consistent(mod):
    stats = mod.tatweel_stats("ااــــا")
    assert stats["removed"] == 4
    assert stats["before"] - stats["after"] == stats["removed"]


def test_has_tatweel_true_and_false(mod):
    assert mod.has_tatweel("نــص") is True
    assert mod.has_tatweel("نص") is False


def test_collapse_default_max_two(mod):
    assert mod.collapse_letter_runs("مممممم") == "مم"


def test_collapse_short_runs_unchanged(mod):
    assert mod.collapse_letter_runs("سلام") == "سلام"


def test_collapse_custom_max_run(mod):
    assert mod.collapse_letter_runs("ااااا", 3) == "ااا"


def test_collapse_mixed_text(mod):
    assert mod.collapse_letter_runs("أهلاااا") == "أهلاا"


def test_collapse_reject_zero(mod):
    with pytest.raises(mod.TatweelError):
        mod.collapse_letter_runs("نص", 0)


def test_collapse_reject_negative(mod):
    with pytest.raises(mod.TatweelError):
        mod.collapse_letter_runs("نص", -3)


def test_collapse_reject_non_int(mod):
    with pytest.raises(mod.TatweelError):
        mod.collapse_letter_runs("نص", "2")


def test_remove_reject_int(mod):
    with pytest.raises(mod.TatweelError):
        mod.remove_tatweel(5)


def test_error_is_value_error(mod):
    assert issubclass(mod.TatweelError, ValueError)

