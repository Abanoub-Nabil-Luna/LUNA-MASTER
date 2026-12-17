"""اختبارات luna_wip_limit — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_wip_limit import (
    aging_report,
    check_wip,
    flow_efficiency,
    suggest_stop,
    throughput_estimate,
)


def test_check_wip():
    over = check_wip({"doing": 5, "review": 1}, {"doing": 3, "review": 3})
    assert over == {"doing": 2}
    assert check_wip({"doing": 1}, {"doing": 2}) == {}
    assert check_wip({}, {"doing": 1}) == {}


def test_suggest_stop():
    stops = suggest_stop({"a": 3, "b": 2}, {"a": 3, "b": 5})
    assert stops == ["a"]
    assert suggest_stop({}, {}) == []


def test_throughput():
    assert throughput_estimate([2, 4], days=7) == 21.0
    assert throughput_estimate([], days=7) == 0.0
    try:
        throughput_estimate([1], days=0)
        assert False
    except ValueError:
        pass


def test_flow_efficiency():
    assert flow_efficiency(3, 10) == 30.0
    try:
        flow_efficiency(11, 10)
        assert False
    except ValueError:
        pass


def test_aging():
    report = aging_report([1, 5, 3])
    assert report == {"oldest": 5, "average": 3.0}
    assert aging_report([]) == {"oldest": 0, "average": 0.0}

