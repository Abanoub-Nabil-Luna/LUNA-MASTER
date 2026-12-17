"""اختبارات شبكة الجدولة: فتحات محاذاة، حدود، وتقاطع وتغطية."""

import pytest

from modules.core.luna_schedule_grid import (
    GridSpec,
    ScheduleGridError,
    overlaps,
    render_grid,
)


def _grid(interval=1000, start=0, end=10_000, slot=200):
    return GridSpec(interval_ms=interval, start_ms=start, end_ms=end, slot_duration_ms=slot)


# -- الإعداد ------------------------------------------------------------------

def test_grid_validation_codes():
    cases = [
        (_grid(interval=0), "interval_invalid"),
        (_grid(end=0), "window_invalid"),
        (_grid(start=100, end=100), "window_invalid"),
        (_grid(slot=0), "slot_invalid"),
        (_grid(slot=1001), "slot_invalid"),
        (_grid(interval=-5), "interval_ms_invalid"),
    ]
    for spec, expected in cases:
        with pytest.raises(ScheduleGridError) as err:
            spec.__post_init__()
        assert err.value.code == expected


def test_window_cap_enforced():
    with pytest.raises(ScheduleGridError) as err:
        GridSpec(interval_ms=1_000, start_ms=0, end_ms=400 * 86_400_000, slot_duration_ms=100)
    assert err.value.code == "window_too_long"


# -- الفتحات والنشاط -----------------------------------------------------------

def test_is_active_boundaries_and_gaps():
    grid = _grid(interval=1000, slot=200)
    assert grid.is_active(0) is True       # بداية شاملة
    assert grid.is_active(199) is True
    assert grid.is_active(200) is False    # نهاية حصرية
    assert grid.is_active(1000) is True    # دورة ثانية
    assert grid.is_active(10_000) is False # بعد النافذة
    assert grid.is_active(9_999) is False  # آخر دورة فتحتها عند 9000..9200
    with pytest.raises(ScheduleGridError) as bad_time:
        grid.is_active(-1)
    assert bad_time.value.code == "time_invalid"


def test_slot_count_deterministic():
    assert _grid(interval=1000, end=10_000, slot=200).slot_count() == 10
    # بقايا أقصر من مدة الفتحة لا تُنشئ فتحة.
    assert _grid(interval=1000, end=10_100, slot=200).slot_count() == 10
    # بقايا تساوي مدة الفتحة أو أكثر تنشئ فتحة إضافية.
    assert _grid(interval=1000, end=10_200, slot=200).slot_count() == 11


def test_slots_between_aligned_and_clipped():
    grid = _grid(interval=1000, start=0, end=10_000, slot=200)
    slots = grid.slots_between(0, 2_500)
    assert slots == ((0, 200), (1000, 1200), (2000, 2200))
    # قص عند حواف المدى المطلوب: فتحة تبدأ قبله وتنتهي بعده تُقص؟ لا —
    # فقط الفتحات المتقاطعة تعاد بحدودها الحقيقية.
    partial = grid.slots_between(100, 1_100)
    assert partial == ((0, 200), (1000, 1200))
    assert grid.slots_between(5_000, 5_000) == ()
    assert grid.slots_between(2_000, 1_000) == ()


def test_slots_between_cap_and_validation():
    grid = _grid(interval=1, start=0, end=10_000, slot=1)
    with pytest.raises(ScheduleGridError) as capped:
        grid.slots_between(0, 10_000)
    assert capped.value.code == "too_many_slots"
    small = _grid(interval=1000, start=0, end=2_000, slot=100)
    with pytest.raises(ScheduleGridError) as bad_time:
        small.slots_between(-1, 1_000)
    assert bad_time.value.code == "from_ms_invalid"


# -- التغطية والتقاطع ---------------------------------------------------------

def test_coverage_fraction_reduced():
    numerator, denominator = _grid(interval=1000, end=10_000, slot=200).coverage_fraction()
    assert (numerator, denominator) == (1, 5)  # 2000/10000
    full = _grid(interval=1000, end=3_000, slot=1000).coverage_fraction()
    assert full == (1, 1)


def test_overlaps_window_logic():
    first = _grid(start=0, end=1_000)
    assert overlaps(first, _grid(start=500, end=2_000)) is True
    assert overlaps(first, _grid(start=1_000, end=2_000)) is False
    assert overlaps(first, _grid(start=5_000, end=6_000)) is False
    with pytest.raises(ScheduleGridError):
        overlaps(first, "nope")  # type: ignore[arg-type]


# -- العرض الحتمي -------------------------------------------------------------

def test_render_grid_deterministic_arabic():
    grid = _grid(interval=1000, end=10_000, slot=200)
    once = render_grid(grid)
    assert once == render_grid(grid)
    assert once == "شبكة الجدولة — فاصل: 1000 | فتحات: 10 | التغطية: 1/5"
    with pytest.raises(ScheduleGridError):
        render_grid("nope")  # type: ignore[arg-type]
