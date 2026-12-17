# -*- coding: utf-8 -*-
"""اختبارات موازن الموجّهات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_prompt_budgeter.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_prompt_budgeter", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PARTS = {"system": "أنت مساعد", "context": "سياق " * 100, "question": "ما المطلوب؟"}


def test_allocation_ratios_hold(mod):
    report = mod.allocate_prompt(PARTS, 1000)
    assert report.allocations == {"system": 300, "context": 450, "question": 250}
    assert report.parts["system"] == "أنت مساعد"


def test_long_context_clipped_on_word(mod):
    report = mod.allocate_prompt(PARTS, 1000)
    clipped = report.parts["context"]
    assert clipped.endswith("…")
    assert len(clipped) <= 451
    assert not clipped[:-1].endswith(" ")


def test_used_and_remaining(mod):
    report = mod.allocate_prompt(PARTS, 1000)
    assert report.used["question"] == len("ما المطلوب؟")
    assert report.remaining == 1000 - sum(report.used.values())


def test_budget_validation(mod):
    for bad in (199, 64_001, 0, -5, "ألف", 500.5, True):
        with pytest.raises(mod.BudgetError):
            mod.allocate_prompt(PARTS, bad)


def test_parts_validation(mod):
    with pytest.raises(mod.BudgetError):
        mod.allocate_prompt("ليس خريطة", 1000)


def test_ratio_validation(mod):
    with pytest.raises(mod.BudgetError):
        mod.allocate_prompt(PARTS, 1000, ratios={"system": 0.5, "context": 0.5, "question": 0.5})
    custom = {"system": 0.5, "context": 0.3, "question": 0.2}
    report = mod.allocate_prompt(PARTS, 1000, ratios=custom)
    assert report.allocations == {"system": 500, "context": 300, "question": 200}


def test_missing_part_treated_empty(mod):
    report = mod.allocate_prompt({"question": "سؤال"}, 400)
    assert report.parts["system"] == "" and report.used["system"] == 0
    assert report.remaining == 400 - len("سؤال")


def test_exact_fit_no_continuation(mod):
    report = mod.allocate_prompt({"question": "س" * 100}, 400)
    assert report.parts["question"] == "س" * 100


def test_dict_shape(mod):
    report = mod.allocate_prompt(PARTS, 1000)
    payload = report.to_dict()
    assert set(payload) == {"budget", "allocations", "used", "remaining"}
