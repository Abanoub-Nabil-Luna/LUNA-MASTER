"""اختبارات luna_port_range — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_port_range import (
    contains,
    intersect,
    is_valid_port,
    merge_ranges,
    parse_spec,
    ranges_total,
    subtract,
    to_spec,
    well_known,
)


def test_is_valid_port():
    assert is_valid_port(80) is True
    assert is_valid_port(65535) is True
    assert is_valid_port(0) is False
    assert is_valid_port(65536) is False
    assert is_valid_port("x") is False


def test_parse_spec_single():
    assert parse_spec("80") == [(80, 80)]


def test_parse_spec_mixed():
    out = parse_spec("80,443,1000-2000")
    assert out == [(80, 80), (443, 443), (1000, 2000)]


def test_parse_spec_merges():
    assert parse_spec("10-20,15-25") == [(10, 25)]
    assert parse_spec("10,11,12") == [(10, 12)]


def test_parse_spec_invalid():
    for bad in ["", "0", "70000", "50-20", "80-"]:
        try:
            parse_spec(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_merge_ranges_unsorted():
    assert merge_ranges([(100, 200), (1, 50)]) == [(1, 50), (100, 200)]


def test_ranges_total():
    assert ranges_total([(80, 80), (1000, 1004)]) == 6


def test_contains():
    ranges = parse_spec("80,1000-2000")
    assert contains(ranges, 80) is True
    assert contains(ranges, 1500) is True
    assert contains(ranges, 81) is False


def test_intersect():
    out = intersect([(10, 50)], [(30, 100)])
    assert out == [(30, 50)]
    assert intersect([(1, 5)], [(6, 9)]) == []


def test_subtract():
    out = subtract([(10, 50)], [(20, 30)])
    assert out == [(10, 19), (31, 50)]
    out2 = subtract([(10, 20)], [(10, 20)])
    assert out2 == []


def test_to_spec():
    assert to_spec([(80, 80), (1000, 1002)]) == "80,1000-1002"


def test_well_known():
    assert well_known(80) == "http"
    assert well_known(443) == "https"
    assert well_known(1) is None
