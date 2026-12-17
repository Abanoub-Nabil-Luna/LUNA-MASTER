# -*- coding: utf-8 -*-
"""اختبارات نموذج استعادة التبويبات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_tab_restore_model.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_tab_restore_model", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_close_enters_history_newest_first(mod):
    model = mod.TabRestoreModel()
    model.open_tab("أ")
    model.open_tab("ب")
    model.close_tab("أ")
    model.close_tab("ب")
    assert model.history() == ["ب", "أ"]


def test_restore_last_returns_newest_closed(mod):
    model = mod.TabRestoreModel()
    model.open_tab("أ")
    model.open_tab("ب")
    model.close_tab("أ")
    model.close_tab("ب")
    assert model.restore_last() == "ب"
    assert "ب" in model.open_tabs()
    assert model.history() == ["أ"]


def test_restore_empty_rejected(mod):
    with pytest.raises(mod.TabError) as exc:
        mod.TabRestoreModel().restore_last()
    assert "لا تبويبات" in str(exc.value)


def test_history_limit_trims(mod):
    model = mod.TabRestoreModel(history_limit=2)
    for name in ("أ", "ب", "ج", "د"):
        model.open_tab(name)
        model.close_tab(name)
    assert model.history() == ["د", "ج"]


def test_pinned_cannot_close(mod):
    model = mod.TabRestoreModel()
    model.open_tab("مهم", pinned=True)
    with pytest.raises(mod.TabError) as exc:
        model.close_tab("مهم")
    assert "مثبت" in str(exc.value)


def test_unpin_then_close(mod):
    model = mod.TabRestoreModel()
    model.open_tab("مهم", pinned=True)
    model.unpin("مهم")
    model.close_tab("مهم")
    assert model.history() == ["مهم"]


def test_unpin_not_pinned_rejected(mod):
    model = mod.TabRestoreModel()
    model.open_tab("عادي")
    with pytest.raises(mod.TabError):
        model.unpin("عادي")


def test_duplicate_open_rejected(mod):
    model = mod.TabRestoreModel()
    model.open_tab("أ")
    with pytest.raises(mod.TabError) as exc:
        model.open_tab("أ")
    assert "مفتوح بالفعل" in str(exc.value)


def test_close_not_open_rejected(mod):
    model = mod.TabRestoreModel()
    with pytest.raises(mod.TabError):
        model.close_tab("غائب")


def test_key_validation(mod):
    model = mod.TabRestoreModel()
    for bad in ("", "   ", None, 42):
        with pytest.raises(mod.TabError):
            model.open_tab(bad)


def test_history_limit_validation(mod):
    for bad in (0, 101, True, "عشرة", 2.5):
        with pytest.raises(mod.TabError):
            mod.TabRestoreModel(history_limit=bad)


def test_is_pinned(mod):
    model = mod.TabRestoreModel()
    model.open_tab("مثبت", pinned=True)
    model.open_tab("عادي")
    assert model.is_pinned("مثبت") is True
    assert model.is_pinned("عادي") is False
