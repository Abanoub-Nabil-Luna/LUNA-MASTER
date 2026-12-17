# -*- coding: utf-8 -*-
"""اختبارات محدد الوتيرة الصلب — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_rate_limiter.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_rate_limiter", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def limiter(cap=3, window=60):
    return mod.HardLimiter(window_seconds=window, max_per_window=cap)


def test_third_granted_fourth_denied(mod):
    hard = limiter(cap=3)
    decision = hard.decide("2026-12-17T10:00:30", 2)
    assert decision.granted is True and decision.index == 3
    denied = hard.decide("2026-12-17T10:00:40", 3)
    assert denied.granted is False and denied.index == 0


def test_fixed_windows_not_sliding(mod):
    hard = limiter(cap=1, window=60)
    # 10:00:59 نافذة 10:00 — ممتلئة ⇒ رفض
    assert hard.decide("2026-12-17T10:00:59", 1).granted is False
    # 10:01:00 نافذة جديدة ⇒ سماح
    fresh = hard.decide("2026-12-17T10:01:00", 0)
    assert fresh.granted is True
    assert fresh.window_start == "2026-12-17T10:01:00+00:00"


def test_next_window_start(mod):
    hard = limiter(cap=1, window=300)
    decision = hard.decide("2026-12-17T10:02:00", 1)
    assert decision.granted is False
    assert decision.next_window_start == "2026-12-17T10:05:00+00:00"


def test_window_alignment_is_epoch_floored(mod):
    hard = limiter(cap=2, window=60)
    decision = hard.decide("2026-12-17T10:07:23", 0)
    assert decision.window_start == "2026-12-17T10:07:00+00:00"


def test_constructor_validation(mod):
    for window in (0, -1, 86401, "دقيقة", True, 30.5):
        with pytest.raises(mod.RateLimitError):
            mod.HardLimiter(window_seconds=window, max_per_window=5)
    for cap in (0, -3, 10_001, "كثير", True):
        with pytest.raises(mod.RateLimitError):
            mod.HardLimiter(window_seconds=60, max_per_window=cap)


def test_decide_validation(mod):
    hard = limiter()
    with pytest.raises(mod.RateLimitError):
        hard.decide("ليس طابعًا", 0)
    for bad in (-1, "ثلاثة", True, 2.0):
        with pytest.raises(mod.RateLimitError):
            hard.decide("2026-12-17T10:00:00", bad)


def test_classify_log_distribution(mod):
    hard = limiter(cap=2, window=60)
    log = [
        "2026-12-17T10:00:10", "2026-12-17T10:00:20", "2026-12-17T10:00:30",  # نافذة 10:00: 3 ⇒ 2 سماح 1 رفض
        "2026-12-17T10:01:05",  # نافذة 10:01: 1 ⇒ سماح
        "2026-12-17T10:02:59", "2026-12-17T10:02:59",  # نافذة 10:02: 2 ⇒ سماح
    ]
    report = mod.classify_log(log, hard)
    assert report["granted"] == 5 and report["denied"] == 1
    assert report["invalid"] == []
    assert report["per_window"]["2026-12-17T10:00:00+00:00"] == {"count": 3, "denied": 1}


def test_classify_log_invalid_declared(mod):
    hard = limiter()
    report = mod.classify_log(["2026-12-17T10:00:10", "خربشة", None], hard)
    assert report["granted"] == 1
    assert report["invalid"] == ["خربشة", "None"]


def test_classify_log_rejects_non_list(mod):
    with pytest.raises(mod.RateLimitError):
        mod.classify_log("ليست قائمة", limiter())


def test_decision_dict_shape(mod):
    payload = limiter().decide("2026-12-17T10:00:00", 0).to_dict()
    assert set(payload) == {"granted", "window_start", "index", "next_window_start"}
