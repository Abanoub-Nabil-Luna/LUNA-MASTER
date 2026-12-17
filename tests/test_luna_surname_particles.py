# -*- coding: utf-8 -*-
"""اختبارات جذر اللقب من السوابق — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_surname_particles.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_surname_particles", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_bin_prefix(mod):
    assert mod.family_core("بن سالم") == "سالم"


def test_ibn_prefix(mod):
    assert mod.family_core("ابن خالد") == "خالد"


def test_definite_article(mod):
    assert mod.family_core("الخالدي") == "خالدي"


def test_plain_name_unchanged(mod):
    assert mod.family_core("سالم") == "سالم"


def test_single_removal_only(mod):
    assert mod.family_core("بن الدين") == "الدين"


def test_article_alone_unchanged(mod):
    assert mod.family_core("ال") == "ال"


def test_spaces_trimmed(mod):
    assert mod.family_core("  سالم  ") == "سالم"


def test_prefix_needs_space(mod):
    assert mod.family_core("بنغازي") == "بنغازي"


def test_result_non_empty(mod):
    for name in ("بن سالم", "ابن خالد", "الخالدي", "سالم"):
        assert mod.family_core(name) != ""


def test_reject_non_str(mod):
    with pytest.raises(mod.SurnameParticleError):
        mod.family_core(5)


def test_reject_none(mod):
    with pytest.raises(mod.SurnameParticleError):
        mod.family_core(None)


def test_reject_empty(mod):
    with pytest.raises(mod.SurnameParticleError):
        mod.family_core("")


def test_reject_spaces_only(mod):
    with pytest.raises(mod.SurnameParticleError):
        mod.family_core("   ")


def test_error_is_value_error(mod):
    assert issubclass(mod.SurnameParticleError, ValueError)
