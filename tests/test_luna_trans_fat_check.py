"""اختبارات luna_trans_fat_check — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_trans_fat_check import (
    energy_from_trans,
    label_check,
    safe_daily_room,
    trans_fat_pct,
    who_verdict,
)


def test_trans_fat_pct():
    assert trans_fat_pct(0.5, 20) == 2.5
    assert trans_fat_pct(0, 20) == 0.0
    try:
        trans_fat_pct(1, 0)
        assert False
    except ValueError:
        pass


def test_who_verdict():
    assert who_verdict(0.9) == "ok"
    assert who_verdict(1.0) == "over"
    assert who_verdict(0.99) == "ok"
    try:
        who_verdict(-1)
        assert False
    except ValueError:
        pass


def test_energy_from_trans():
    assert energy_from_trans(2) == 18.0
    assert energy_from_trans(0) == 0.0
    try:
        energy_from_trans(-1)
        assert False
    except ValueError:
        pass


def test_label_check():
    assert label_check(1, 200) == 4.5
    assert label_check(0, 200) == 0.0
    try:
        label_check(1, 0)
        assert False
    except ValueError:
        pass


def test_safe_daily_room():
    assert safe_daily_room(1.0) == 1.2
    assert safe_daily_room(3.0) == 0.0
    assert safe_daily_room(0) == 2.2
