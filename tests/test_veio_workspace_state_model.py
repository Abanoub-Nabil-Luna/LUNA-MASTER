# -*- coding: utf-8 -*-
"""اختبارات حالة مساحة العمل — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_workspace_state_model.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_workspace_state_model", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


STATE = {
    "tabs": ["محرر", "سجل"],
    "panels": {"أدوات": "docked", "معاينة": "floating"},
    "selection": "محرر",
    "scroll": {"سجل": 120},
}


def test_valid_state_roundtrip(mod):
    state = mod.make_workspace_state(STATE)
    payload = state.to_dict()
    assert payload["tabs"] == ["محرر", "سجل"]
    assert payload["panels"]["معاينة"] == "floating"
    assert payload["scroll"] == {"سجل": 120}


def test_unknown_section_rejected(mod):
    bad = dict(STATE, secret="قيمة")
    with pytest.raises(mod.WorkspaceError):
        mod.make_workspace_state(bad)


def test_missing_section_rejected(mod):
    incomplete = {key: value for key, value in STATE.items() if key != "scroll"}
    with pytest.raises(mod.WorkspaceError):
        mod.make_workspace_state(incomplete)


def test_duplicate_tabs_rejected(mod):
    bad = dict(STATE, tabs=["أ", "أ"])
    with pytest.raises(mod.WorkspaceError):
        mod.make_workspace_state(bad)
    bad2 = dict(STATE, tabs=["أ", "  "])
    with pytest.raises(mod.WorkspaceError):
        mod.make_workspace_state(bad2)


def test_unknown_panel_mode_rejected(mod):
    bad = dict(STATE, panels={"أدوات": "معلق في الهواء"})
    with pytest.raises(mod.WorkspaceError):
        mod.make_workspace_state(bad)


def test_bad_scroll_rejected(mod):
    bad = dict(STATE, scroll={"سجل": -5})
    with pytest.raises(mod.WorkspaceError):
        mod.make_workspace_state(bad)
    bad2 = dict(STATE, scroll="ليست خريطة")
    with pytest.raises(mod.WorkspaceError):
        mod.make_workspace_state(bad2)


def test_diff_tabs(mod):
    before = mod.make_workspace_state(STATE)
    after = mod.make_workspace_state(dict(STATE, tabs=["سجل", "بحث"]))
    diff = mod.workspace_diff(before, after)
    assert diff["tabs_added"] == ["بحث"]
    assert diff["tabs_removed"] == ["محرر"]


def test_diff_panels_and_scroll_and_selection(mod):
    before = mod.make_workspace_state(STATE)
    changed = dict(STATE,
                   panels={"أدوات": "hidden", "معاينة": "floating"},
                   scroll={"سجل": 200, "بحث": 0},
                   selection="سجل")
    after = mod.make_workspace_state(changed)
    diff = mod.workspace_diff(before, after)
    assert diff["panels_changed"] == ["أدوات"]
    assert diff["scroll_changed"] == ["بحث", "سجل"]
    assert diff["selection_changed"] is True


def test_diff_same_state_clean(mod):
    state = mod.make_workspace_state(STATE)
    diff = mod.workspace_diff(state, state)
    assert diff == {"tabs_added": [], "tabs_removed": [], "panels_changed": [],
                    "selection_changed": False, "scroll_changed": []}


def test_diff_requires_states(mod):
    with pytest.raises(mod.WorkspaceError):
        mod.workspace_diff(STATE, mod.make_workspace_state(STATE))
