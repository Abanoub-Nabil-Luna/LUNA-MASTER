# -*- coding: utf-8 -*-
"""اختبارات حارس احتواء المسارات (luna_path_containment_guard) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_path_containment_guard.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_path_containment_guard", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_relative_path_contained(mod):
    assert mod.is_contained("docs/readme.md") is True
    assert mod.escape_reasons("docs/readme.md") == []


def test_dotdot_escape_detected(mod):
    assert mod.is_contained("docs/../secret") is False
    assert mod.escape_reasons("docs/../secret") == ["dotdot"]


def test_leading_dotdot_detected(mod):
    assert mod.escape_reasons("../x") == ["dotdot"]


def test_absolute_rejected(mod):
    assert mod.is_contained("/etc/passwd") is False
    assert mod.escape_reasons("/etc/passwd") == ["absolute"]


def test_drive_letter_rejected(mod):
    assert mod.escape_reasons("C:/Users/x") == ["drive"]
    assert mod.is_contained("C:/Users/x") is False


def test_unc_rejected(mod):
    unc = mod.BACKSLASH + mod.BACKSLASH + "server" + mod.BACKSLASH + "share"
    assert mod.escape_reasons(unc) == ["unc"]
    assert mod.is_contained(unc) is False


def test_normalize_backslashes(mod):
    assert mod.normalize_rel_path("." + mod.BACKSLASH + "docs" + mod.BACKSLASH + "a.md") == "docs/a.md"


def test_normalize_collapses_and_drops_dot(mod):
    assert mod.normalize_rel_path("a//b/./c") == "a/b/c"


def test_normalize_keeps_dotdot_visible(mod):
    assert mod.normalize_rel_path("docs/../secret") == "docs/../secret"


def test_normalize_no_leading_trailing_slash(mod):
    normalized = mod.normalize_rel_path("/docs/")
    assert normalized == "docs"
    assert not normalized.startswith("/") and not normalized.endswith("/")


def test_unicode_path_ok(mod):
    assert mod.is_contained("مجلد/ملف.txt") is True


def test_reject_empty_path(mod):
    with pytest.raises(mod.PathGuardError):
        mod.is_contained("")


def test_reject_non_string(mod):
    with pytest.raises(mod.PathGuardError):
        mod.is_contained(7)
    with pytest.raises(mod.PathGuardError):
        mod.normalize_rel_path(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.PathGuardError, ValueError)
