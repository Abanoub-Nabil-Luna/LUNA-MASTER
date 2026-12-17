# -*- coding: utf-8 -*-
"""اختبارات محرر خطط الأتمتة — offscreen بالكامل."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "loky_automation_editor.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("loky_automation_editor", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def plan(**overrides):
    base = {
        "plan_id": "nightly-report",
        "trigger": {"kind": "schedule", "params": {"every_minutes": 60}},
        "steps": [
            {"step_id": "s1", "action": "run_tool", "params": {"tool": "report"}},
            {"step_id": "s2", "action": "notify", "params": {"channel": "desk"}},
        ],
    }
    base.update(overrides)
    return base


def test_valid_plan_passes(mod):
    assert mod.validate_plan(plan()) == []
    normalized = mod.normalize_plan(plan())
    assert normalized["plan_id"] == "nightly-report"
    assert len(normalized["steps"]) == 2


def test_trigger_validation(mod):
    problems = mod.validate_plan(plan(trigger={"kind": "telepathy", "params": {}}))
    assert any("مشغل" in p for p in problems)
    problems = mod.validate_plan(plan(trigger={"kind": "schedule", "params": {"every_minutes": 0}}))
    assert any("every_minutes" in p for p in problems)
    problems = mod.validate_plan(plan(trigger={"kind": "file_watch", "params": {"path": "../x"}}))
    assert any("آمن" in p for p in problems)
    problems = mod.validate_plan(plan(trigger={"kind": "manual", "params": {"x": 1}}))
    assert any("manual" in p for p in problems)


def test_steps_validation(mod):
    problems = mod.validate_plan(plan(steps=[]))
    assert any("steps" in p for p in problems)
    duplicated = plan(steps=[{"step_id": "s1", "action": "notify", "params": {}},
                             {"step_id": "s1", "action": "wait", "params": {}}])
    assert any("مكرر" in p for p in mod.validate_plan(duplicated))
    unknown = plan(steps=[{"step_id": "s1", "action": "summon", "params": {}}])
    assert any("غير معروف" in p for p in mod.validate_plan(unknown))


def test_guards_validation_and_default(mod):
    problems = mod.validate_plan(plan(guards={"max_steps": 0}))
    assert any("max_steps" in p for p in problems)
    problems = mod.validate_plan(plan(guards={"dry_run_only": "نعم"}))
    assert any("bool" in p for p in problems)
    normalized = mod.normalize_plan(plan())
    assert normalized["guards"]["max_steps"] == 50


def test_max_steps_guard_blocks_long_plans(mod):
    long_steps = [{"step_id": f"s{i}", "action": "wait", "params": {}} for i in range(4)]
    problems = mod.validate_plan(plan(steps=long_steps, guards={"max_steps": 3}))
    assert any("يتجاوز" in p for p in problems)


def test_normalize_raises_on_problems(mod):
    with pytest.raises(mod.PlanError):
        mod.normalize_plan(plan(plan_id="  "))
    with pytest.raises(mod.PlanError):
        mod.normalize_plan("ليست خطة")


def test_json_roundtrip(mod):
    text = mod.to_json(plan(guards={"dry_run_only": True}))
    restored = mod.from_json(text)
    assert restored["plan_id"] == "nightly-report"
    assert restored["guards"]["dry_run_only"] is True
    assert mod.to_json(restored) == text
    with pytest.raises(mod.PlanError):
        mod.from_json("{مكسور")


def test_summary_shape(mod):
    summary = mod.plan_summary(plan())
    assert summary["plan_id"] == "nightly-report"
    assert summary["trigger"] == "schedule"
    assert summary["steps"] == 2
    assert summary["actions"] == ["notify", "run_tool"]
    assert summary["dry_run_only"] is False


def test_on_error_validated(mod):
    bad = plan(steps=[{"step_id": "s1", "action": "wait", "params": {}, "on_error": "explode"}])
    assert mod.validate_plan(bad)
    ok = plan(steps=[{"step_id": "s1", "action": "wait", "params": {}, "on_error": "continue"}])
    assert mod.validate_plan(ok) == []
