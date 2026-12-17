# -*- coding: utf-8 -*-
"""اختبارات دمج الإعدادات العميق — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_config_merger_deep.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_config_merger_deep", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


DEFAULTS = {"ui": {"theme": "dark", "font": 12}, "net": {"retries": 3}}
DEVICE = {"ui": {"theme": "light"}, "net": {"timeout": 30}}
USER = {"ui": {"font": 14}}


def test_deep_merge_nested_dicts(mod):
    merged = mod.deep_merge(DEFAULTS, DEVICE)
    assert merged["ui"] == {"theme": "light", "font": 12}
    assert merged["net"] == {"retries": 3, "timeout": 30}


def test_lists_replaced_wholesale(mod):
    merged = mod.deep_merge({"pins": [1, 2, 3]}, {"pins": [9]})
    assert merged["pins"] == [9]


def test_originals_untouched(mod):
    mod.deep_merge(DEFAULTS, DEVICE)
    assert DEFAULTS["ui"]["theme"] == "dark"
    assert "timeout" not in DEFAULTS["net"]


def test_three_layers_ordered(mod):
    merged = mod.merge_layers([DEFAULTS, DEVICE, USER])
    assert merged["ui"] == {"theme": "light", "font": 14}
    assert merged["net"]["retries"] == 3 and merged["net"]["timeout"] == 30


def test_drop_none_policy(mod):
    layers = [{"a": 1, "b": 2}, {"a": None}]
    assert mod.merge_layers(layers, drop_none=True) == {"b": 2}
    assert mod.merge_layers(layers, drop_none=False)["a"] is None


def test_merge_report_decisions(mod):
    report = mod.merge_report([DEFAULTS, DEVICE, USER])
    assert report["merged"]["ui"]["font"] == 14
    paths = [decision["path"] for decision in report["decisions"]]
    assert "ui.theme" in paths and "ui.font" in paths
    theme = next(d for d in report["decisions"] if d["path"] == "ui.theme")
    assert theme["from"] == "dark" and theme["to"] == "light"


def test_no_decision_for_identical_values(mod):
    report = mod.merge_report([{"a": 1}, {"a": 1}])
    assert report["decision_count"] == 0


def test_validation(mod):
    with pytest.raises(mod.MergeError):
        mod.merge_layers([])
    with pytest.raises(mod.MergeError):
        mod.merge_layers([{"a": 1}, "ليست طبقة"])
    with pytest.raises(mod.MergeError):
        mod.deep_merge({"a": 1}, [1, 2])


def test_deterministic_key_order(mod):
    merged1 = mod.merge_layers([{"ب": 1, "أ": 2}, {"ج": 3}])
    merged2 = mod.merge_layers([{"أ": 2, "ب": 1}, {"ج": 3}])
    assert list(merged1.keys()) == list(merged2.keys()) == ["أ", "ب", "ج"]
