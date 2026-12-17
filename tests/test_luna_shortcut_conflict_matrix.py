# -*- coding: utf-8 -*-
"""اختبارات مصفوفة تعارض الاختصارات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_shortcut_conflict_matrix.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_shortcut_conflict_matrix", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_normalize_reorders_modifiers(mod):
    assert mod.normalize_combo("k+ctrl+shift") == "ctrl+shift+k"
    assert mod.normalize_combo(["alt", "F4"]) == "alt+f4"
    assert mod.normalize_combo("Ctrl+Alt+Del") == "ctrl+alt+del"


def test_normalize_rejections(mod):
    for bad in ("", "+", "ctrl", "ctrl+a+b", 42, None, []):
        with pytest.raises(mod.ShortcutError):
            mod.normalize_combo(bad)


def test_duplicate_in_same_context_rejected(mod):
    matrix = mod.ShortcutConflictMatrix()
    matrix.register("ctrl+s", "save")
    with pytest.raises(mod.ShortcutError) as exc:
        matrix.register("CTRL+S", "save-as")
    assert "تعارض" in str(exc.value)


def test_same_combo_different_contexts_allowed(mod):
    matrix = mod.ShortcutConflictMatrix()
    matrix.register("ctrl+s", "save", context="editor")
    matrix.register("ctrl+s", "send", context="chat")
    assert matrix.lookup("ctrl+s", "editor")["command"] == "save"
    assert matrix.lookup("ctrl+s", "chat")["command"] == "send"


def test_specific_overrides_global(mod):
    matrix = mod.ShortcutConflictMatrix()
    matrix.register("ctrl+k", "global-link")
    matrix.register("ctrl+k", "editor-link", context="editor")
    result = matrix.lookup("ctrl+k", "editor")
    assert result["command"] == "editor-link"
    assert "inherited_from" not in result


def test_fallback_to_global_with_marker(mod):
    matrix = mod.ShortcutConflictMatrix()
    matrix.register("ctrl+p", "print")
    result = matrix.lookup("ctrl+p", "viewer")
    assert result["command"] == "print"
    assert result["inherited_from"] == "global"


def test_lookup_missing_returns_none(mod):
    matrix = mod.ShortcutConflictMatrix()
    matrix.register("ctrl+z", "undo")
    assert matrix.lookup("ctrl+y") is None
    assert matrix.lookup("ctrl+y", "editor") is None


def test_conflicts_reports_cross_context(mod):
    matrix = mod.ShortcutConflictMatrix()
    matrix.register("ctrl+d", "duplicate", context="editor")
    matrix.register("ctrl+d", "bookmark", context="browser")
    matrix.register("ctrl+e", "export")
    pairs = matrix.conflicts()
    assert len(pairs) == 1
    assert pairs[0]["combo"] == "ctrl+d"
    assert {pairs[0]["a"]["context"], pairs[0]["b"]["context"]} == {"editor", "browser"}


def test_register_validation(mod):
    matrix = mod.ShortcutConflictMatrix()
    for bad_command in ("", "   ", 42):
        with pytest.raises(mod.ShortcutError):
            matrix.register("ctrl+x", bad_command)
    for bad_context in ("", "   "):
        with pytest.raises(mod.ShortcutError):
            matrix.register("ctrl+x", "cmd", context=bad_context)
    with pytest.raises(mod.ShortcutError):
        matrix.register("", "cmd")


def test_bindings_listing(mod):
    matrix = mod.ShortcutConflictMatrix()
    matrix.register("ctrl+s", "save")
    matrix.register("f5", "refresh", context="viewer")
    bindings = matrix.bindings()
    assert len(bindings) == 2
    assert set(bindings[0]) == {"combo", "context", "command", "global"}
    assert bindings[0]["global"] is True
    assert bindings[1]["global"] is False
