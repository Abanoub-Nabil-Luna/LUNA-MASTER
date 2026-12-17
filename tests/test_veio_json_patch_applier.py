# -*- coding: utf-8 -*-
"""اختبارات مطبّق رقع JSON — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_json_patch_applier.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_json_patch_applier", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


DOC = {"ui": {"theme": "dark", "pins": [1, 2, 3]}, "name": "لونا"}


def test_get_path_reads_nested(mod):
    assert mod.get_path(DOC, "ui.theme") == "dark"
    assert mod.get_path(DOC, "ui.pins.1") == 2
    assert mod.get_path(DOC, "name") == "لونا"


def test_get_path_rejects_missing(mod):
    with pytest.raises(mod.PatchError):
        mod.get_path(DOC, "ui.ghost")
    with pytest.raises(mod.PatchError):
        mod.get_path(DOC, "ui.pins.9")
    with pytest.raises(mod.PatchError):
        mod.get_path(DOC, "name.deep")
    with pytest.raises(mod.PatchError):
        mod.get_path(DOC, "")


def test_path_syntax_rejected(mod):
    for bad in ("$.ui", "ui..theme", "ui(x)", "  "):
        with pytest.raises(mod.PatchError):
            mod.get_path(DOC, bad)


def test_set_path_overwrites_leaf(mod):
    updated = mod.set_path(DOC, "ui.theme", "light")
    assert updated["ui"]["theme"] == "light"
    assert DOC["ui"]["theme"] == "dark"  # الأصل سليم


def test_set_path_creates_intermediate(mod):
    updated = mod.set_path(DOC, "plugins.scan.enabled", True)
    assert updated["plugins"]["scan"]["enabled"] is True
    assert "plugins" not in DOC


def test_set_path_type_conflict_rejected(mod):
    with pytest.raises(mod.PatchError):
        mod.set_path(DOC, "name", {"ليس": "نصًا"})
    with pytest.raises(mod.PatchError):
        mod.set_path(DOC, "ui.theme", 42)


def test_set_list_index(mod):
    updated = mod.set_path(DOC, "ui.pins.0", 99)
    assert updated["ui"]["pins"] == [99, 2, 3]
    with pytest.raises(mod.PatchError):
        mod.set_path(DOC, "ui.pins.7", 1)
    with pytest.raises(mod.PatchError):
        mod.set_path(DOC, "ui.pins.x", 1)


def test_remove_path(mod):
    updated = mod.remove_path(DOC, "ui.theme")
    assert "theme" not in updated["ui"]
    updated2 = mod.remove_path(DOC, "ui.pins.1")
    assert updated2["ui"]["pins"] == [1, 3]
    with pytest.raises(mod.PatchError):
        mod.remove_path(DOC, "ui.ghost")
    with pytest.raises(mod.PatchError):
        mod.remove_path(DOC, "ui.pins.9")


def test_apply_patch_sequence(mod):
    result = mod.apply_patch(DOC, [
        {"op": "set", "path": "ui.theme", "value": "light"},
        {"op": "set", "path": "version", "value": 7},
        {"op": "remove", "path": "name"},
    ])
    assert result["ui"]["theme"] == "light"
    assert result["version"] == 7
    assert "name" not in result
    assert DOC == {"ui": {"theme": "dark", "pins": [1, 2, 3]}, "name": "لونا"}


def test_apply_patch_failures(mod):
    with pytest.raises(mod.PatchError):
        mod.apply_patch(DOC, [{"op": "set", "path": "x"}])
    with pytest.raises(mod.PatchError):
        mod.apply_patch(DOC, [{"op": "move", "path": "x"}])
    with pytest.raises(mod.PatchError):
        mod.apply_patch(DOC, ["ليست عملية"])
    with pytest.raises(mod.PatchError):
        mod.apply_patch(DOC, {"op": "set"})
