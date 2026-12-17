"""اختبارات luna_binary_watch — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_binary_watch import (
    leds_to_time,
    read_binary_watch,
    time_bits,
    watch_leds_for,
)


def test_read():
    assert read_binary_watch(0) == ["0:00"]
    assert read_binary_watch(1)[0] == "0:01"
    assert len(read_binary_watch(10)) == 0
    assert len(read_binary_watch(-1)) == 0
    assert len(read_binary_watch(2)) > 0


def test_time_bits():
    assert time_bits("0:00") == 0
    assert time_bits("11:59") == 6
    assert time_bits("1:01") == 2


def test_time_bits_bad():
    try:
        time_bits("13:00")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_leds_round_trip():
    leds = watch_leds_for(11, 59)
    assert leds_to_time(leds) == "11:59"
    assert leds_to_time(watch_leds_for(0, 0)) == "0:00"


def test_leds_bad():
    try:
        leds_to_time([1] * 11)
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        leds_to_time([1] * 10)
        assert False, "expected ValueError"
    except ValueError:
        pass
