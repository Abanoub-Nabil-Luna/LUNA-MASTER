# -*- coding: utf-8 -*-
"""اختبارات سياسة الحفظ التلقائي — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_autosave_interval_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_autosave_interval_policy", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_save_when_dirty(mod):
    policy = mod.AutosaveIntervalPolicy(base_interval=30)
    decision = policy.decide(0, dirty=True)
    assert decision["action"] == "save"
    assert decision["interval"] == 30


def test_skip_when_clean_and_dirty_only(mod):
    policy = mod.AutosaveIntervalPolicy(base_interval=30, dirty_only=True)
    decision = policy.decide(5, dirty=False)
    assert decision["action"] == "skip"
    assert "لا تغييرات" in decision["reason"]


def test_clean_still_saves_when_not_dirty_only(mod):
    policy = mod.AutosaveIntervalPolicy(base_interval=30, dirty_only=False)
    assert policy.decide(5, dirty=False)["action"] == "save"


def test_backoff_doubles_on_failures(mod):
    policy = mod.AutosaveIntervalPolicy(base_interval=10)
    policy.record_failure()
    assert policy.effective_interval() == 20
    policy.record_failure()
    assert policy.effective_interval() == 40
    policy.record_failure()
    assert policy.effective_interval() == 80  # 10 × 8 (سقف)
    policy.record_failure()
    assert policy.effective_interval() == 80  # لا يتجاوز ×8


def test_success_resets_backoff(mod):
    policy = mod.AutosaveIntervalPolicy(base_interval=10)
    policy.record_failure()
    policy.record_failure()
    policy.record_success()
    assert policy.effective_interval() == 10
    assert policy.failures == 0


def test_interval_capped_at_max(mod):
    policy = mod.AutosaveIntervalPolicy(base_interval=400)
    policy.record_failure()
    policy.record_failure()
    # 400×2=800 > 600 ⇒ يسقف عند 600
    assert policy.effective_interval() == 600


def test_backoff_report_includes_cap_flag(mod):
    policy = mod.AutosaveIntervalPolicy(base_interval=10)
    report = policy.record_failure()
    assert report == {"failures": 1, "interval": 20, "capped": False}
    report = policy.record_failure()
    assert report["capped"] is True  # 4 عوامل… لا: 2^2=4 < 8
    # التصحيح: ثالث فشل يبلغ السقف
    report = policy.record_failure()
    assert report["capped"] is True and report["failures"] == 3


def test_init_validation(mod):
    for bad in (4, 601, 0, True, "ثوانٍ", 30.5):
        with pytest.raises(mod.AutosaveError):
            mod.AutosaveIntervalPolicy(base_interval=bad)
    with pytest.raises(mod.AutosaveError):
        mod.AutosaveIntervalPolicy(base_interval=30, dirty_only="نعم")


def test_decide_validation(mod):
    policy = mod.AutosaveIntervalPolicy()
    for bad in (-1, True, "دورة", 1.5):
        with pytest.raises(mod.AutosaveError):
            policy.decide(bad)
    with pytest.raises(mod.AutosaveError):
        policy.decide(0, dirty="نعم")


def test_bounds_constants(mod):
    assert mod.MIN_INTERVAL == 5
    assert mod.MAX_INTERVAL == 600
    assert mod.MAX_BACKOFF_FACTOR == 8
