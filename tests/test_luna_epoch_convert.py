"""اختبارات luna_epoch_convert — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_epoch_convert import (
    age_of_epoch,
    epoch_from_iso,
    from_epoch,
    from_epoch_ms,
    human_readable,
    is_same_day,
    iso_from_epoch,
    relative_time,
    to_epoch,
    to_epoch_ms,
)


def test_to_epoch_known():
    assert to_epoch("1970-01-01") == 0
    assert to_epoch("1970-01-02") == 86400


def test_to_epoch_ms():
    assert to_epoch_ms("1970-01-01 00:01:00") == 60000


def test_from_epoch():
    assert from_epoch(0).year == 1970
    assert from_epoch(86400).day == 2


def test_from_epoch_ms():
    assert from_epoch_ms(86400000).day == 2


def test_roundtrip():
    for seconds in [0, 1000000, 1600000000]:
        assert to_epoch(from_epoch(seconds)) == seconds


def test_iso_roundtrip():
    seconds = 1600000000
    text = iso_from_epoch(seconds)
    assert epoch_from_iso(text) == seconds


def test_iso_without_tz():
    text = iso_from_epoch(0, with_tz=False)
    assert "+" not in text


def test_epoch_from_iso_z():
    assert epoch_from_iso("1970-01-01T00:00:00Z") == 0


def test_epoch_from_iso_invalid():
    try:
        epoch_from_iso("tomorrow")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_coerce_invalid():
    try:
        to_epoch("not a date")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_relative_time_past():
    text = relative_time(0, now=3600)
    assert text == "منذ 1 ساعة"


def test_relative_time_future():
    text = relative_time(7200, now=0)
    assert text == "بعد 2 ساعة"


def test_relative_time_now():
    assert relative_time(100, now=130) == "الآن"


def test_relative_time_days():
    assert relative_time(0, now=86400 * 3) == "منذ 3 يوم"


def test_age_of_epoch():
    assert age_of_epoch(0, now=86400 * 10) == 10
    assert age_of_epoch(99999999999, now=0) == 0


def test_is_same_day():
    assert is_same_day(100, 500) is True
    assert is_same_day(100, 90000) is False


def test_human_readable():
    assert human_readable(0) == "1970-01-01 00:00 UTC"
