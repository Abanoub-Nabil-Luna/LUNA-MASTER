# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لمتوقع استهلاك البيانات."""
import pytest

from modules.core.loky_link_bandwidth_forecast import BandwidthForecaster

MB = 1024 * 1024


def test_weighted_average_prefers_recent():
    f = BandwidthForecaster(recency_halflife_days=1.0)
    # يوم قديم ضخم ويوم حديث صغير: الوزن للصغير
    avg = f.weighted_average([(10, 10 * MB), (0, 1 * MB)])
    assert avg is not None and avg < 2 * MB


def test_empty_and_zero():
    f = BandwidthForecaster()
    assert f.weighted_average([]) is None
    assert f.weighted_average([(0, 0)]) == 0.0


def test_monthly_projection():
    f = BandwidthForecaster()
    daily = [(i, 100 * MB) for i in range(5)]
    proj = f.monthly_projection(daily)
    assert proj is not None and abs(proj - 3000 * MB) < 3000 * MB * 0.05


def test_projection_days_validation():
    f = BandwidthForecaster()
    with pytest.raises(ValueError):
        f.monthly_projection([(0, 100)], days=0)


def test_quota_warning_levels():
    f = BandwidthForecaster()
    steady = [(i, 100 * MB) for i in range(7)]     # ~3000MB شهريًا
    warn = f.quota_warning(steady, 2000 * MB)
    assert warn is not None and "تجاوز" in warn
    assert f.quota_warning(steady, 5000 * MB) is None
    assert f.quota_warning([], 1000 * MB) is None
    with pytest.raises(ValueError):
        f.quota_warning(steady, 0)


def test_describe_line():
    f = BandwidthForecaster()
    assert "لا بيانات" in f.describe([])
    daily = [(i, 2 * MB) for i in range(3)]
    assert "متوسط يومي: 2.0 ميجابايت" in f.describe(daily)


def test_trend_directions():
    f = BandwidthForecaster()
    rising = [(0, 400), (1, 300), (2, 200), (3, 100)]   # age 0 أحدث
    falling = [(0, 100), (1, 200), (2, 300), (3, 400)]
    stable = [(0, 250), (1, 250), (2, 250), (3, 250)]
    assert f.trend(rising) == "صاعد"
    assert f.trend(falling) == "هابط"
    assert f.trend(stable) == "مستقر"
    assert f.trend([(0, 5)]) == "مستقر"


def test_negative_inputs_rejected():
    f = BandwidthForecaster()
    with pytest.raises(ValueError):
        f.weighted_average([(-1, 100)])
    with pytest.raises(ValueError):
        f.weighted_average([(0, -100)])
