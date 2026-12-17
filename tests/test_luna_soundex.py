"""اختبارات luna_soundex — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_soundex import (
    group_by_soundex,
    soundex,
    soundex_distance,
    soundex_equal,
    soundex_map,
)


def test_soundex_classic():
    assert soundex("Robert") == "R163"
    assert soundex("Rupert") == "R163"
    assert soundex("Ashcraft") == "A261"
    assert soundex("Tymczak") == "T522"
    assert soundex("Pfister") == "P236"


def test_soundex_empty():
    assert soundex("") == "0000"
    assert soundex("123") == "0000"


def test_soundex_equal():
    assert soundex_equal("Robert", "Rupert") is True
    assert soundex_equal("Robert", "Smith") is False


def test_soundex_distance():
    assert soundex_distance("Robert", "Rupert") == 0
    assert soundex_distance("Robert", "Smith") == 4


def test_group_by_soundex():
    groups = group_by_soundex(["Robert", "Rupert", "Smith"])
    assert len(groups) == 2
    assert groups["R163"] == ["Robert", "Rupert"]


def test_soundex_map():
    mapping = soundex_map(["Lee", "Leigh"])
    assert mapping["Lee"] == mapping["Leigh"]
