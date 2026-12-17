"""اختبارات luna_time_ago — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_time_ago import (
    breakdown,
    between_texts,
    compact_ago,
    granularity_of,
    humanize_seconds,
    rounded_ago,
    time_ago,
    time_until,
)


def test_breakdown_basic():
    parts = breakdown(90061)
    assert parts[0] == (1, "يوم")
    assert (1, "ساعة") in parts
    assert (1, "دقيقة") in parts
    assert (1, "ثانية") in parts


def test_breakdown_zero():
    assert breakdown(0) == []


def test_breakdown_negative():
    try:
        breakdown(-5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_time_ago():
    out = time_ago(2 * 86400 + 3 * 3600, depth=2)
    assert out == "2 يوم و3 ساعات مضت"


def test_time_ago_depth_one():
    assert time_ago(2 * 86400 + 3 * 3600, depth=1) == "2 يوم مضت"


def test_time_ago_now():
    assert time_ago(0) == "الآن"


def test_time_until():
    assert time_until(60).startswith("بعد 1 دقيقة")


def test_compact_ago():
    assert compact_ago(2 * 604800) == "منذ 2 أسبوع"
    assert compact_ago(45) == "منذ 45 ثانية"


def test_rounded_ago_arabic_digits():
    out = rounded_ago(3 * 86400)
    assert out.startswith("منذ ٣")
    assert out.endswith("يوم")


def test_granularity():
    assert granularity_of(59) == "ثانية"
    assert granularity_of(61) == "دقيقة"
    assert granularity_of(3601) == "ساعة"
    assert granularity_of(86401) == "يوم"
    assert granularity_of(31536001) == "سنة"


def test_humanize_long():
    assert humanize_seconds(86400) == time_ago(86400)


def test_humanize_compact():
    assert humanize_seconds(3600, style="compact") == "منذ 1 ساعة"


def test_humanize_short():
    out = humanize_seconds(7200, style="short")
    assert out == "2س"


def test_humanize_negative():
    try:
        humanize_seconds(-1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_between_texts():
    assert between_texts(1000, 2000) == "منذ 16 دقيقة"
    assert between_texts(2000, 1000).startswith("بعد")
    assert between_texts(100, 100) == "الآن"
