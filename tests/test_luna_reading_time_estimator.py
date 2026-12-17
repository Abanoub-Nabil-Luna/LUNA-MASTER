# -*- coding: utf-8 -*-
"""اختبارات مقدّر زمن القراءة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_reading_time_estimator.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_reading_time_estimator", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def estimator(mod):
    return mod.ReadingTimeEstimator(wpm=200)


def test_word_count_basic(estimator, mod):
    assert mod.ReadingTimeEstimator.count_words("كلمة كلمتان ثلاث") == 3
    assert mod.ReadingTimeEstimator.count_words("") == 0
    assert mod.ReadingTimeEstimator.count_words("   \n\t  ") == 0


def test_estimate_ceil_rounding(estimator):
    # 250 كلمة بمعدل 200 ⇒ ceil = 2 دقيقة
    text = "كلمة " * 250
    result = estimator.estimate(text)
    assert result["words"] == 250
    assert result["minutes"] == 2
    assert result["seconds_total"] == 75


def test_exact_multiple_no_extra_minute(estimator):
    text = "كلمة " * 400
    result = estimator.estimate(text)
    assert result["minutes"] == 2


def test_empty_text_zero_minutes(estimator):
    result = estimator.estimate("")
    assert result == {"words": 0, "minutes": 0, "seconds_total": 0, "wpm": 200}


def test_default_arabic_wpm(mod):
    default = mod.ReadingTimeEstimator()
    assert default.wpm == mod.DEFAULT_WPM == 180
    text = "كلمة " * 180
    assert default.estimate(text)["minutes"] == 1


def test_wpm_validation(mod):
    for bad in (99, 401, 0, True, "سريع", 200.5):
        with pytest.raises(mod.ReadingError):
            mod.ReadingTimeEstimator(wpm=bad)


def test_estimate_many(estimator):
    result = estimator.estimate_many(["كلمة " * 100, "كلمة " * 150])
    assert result["texts"] == 2
    assert result["words"] == 250
    assert result["minutes"] == 2


def test_estimate_many_empty_list(estimator):
    result = estimator.estimate_many([])
    assert result == {"texts": 0, "words": 0, "minutes": 0, "wpm": 200}


def test_estimate_many_rejects_bad_entry(estimator, mod):
    with pytest.raises(mod.ReadingError):
        estimator.estimate_many(["نص سليم", 42])


def test_estimate_many_not_list(estimator, mod):
    with pytest.raises(mod.ReadingError):
        estimator.estimate_many("نص مباشر")


def test_count_words_non_string(mod):
    with pytest.raises(mod.ReadingError):
        mod.ReadingTimeEstimator.count_words(42)
