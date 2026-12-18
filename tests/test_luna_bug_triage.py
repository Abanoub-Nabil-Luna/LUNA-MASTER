"""اختبارات luna_bug_triage — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bug_triage import (
    backlog_stats,
    queue_order,
    sla_hours,
    triage_priority,
    validate_severity,
)


def test_validate_severity():
    assert validate_severity(1) == "critical"
    assert validate_severity(4) == "trivial"
    try:
        validate_severity(5)
        assert False
    except ValueError:
        pass


def test_triage_priority():
    assert triage_priority(1, 5) == "p0"
    assert triage_priority(2, 10) == "p1"
    assert triage_priority(4, 5000) == "p1"
    assert triage_priority(3, 10) == "p2"
    assert triage_priority(4, 10) == "p3"


def test_queue_order():
    bugs = {
        "b1": {"severity": 3, "users": 5},
        "b2": {"severity": 1, "users": 1},
        "b3": {"severity": 4, "users": 2},
    }
    order = queue_order(bugs)
    assert order[0] == ("b2", "p0")
    assert order[1] == ("b1", "p2")
    assert order[2] == ("b3", "p3")


def test_backlog_stats():
    bugs = {
        "b1": {"severity": 1, "users": 1},
        "b2": {"severity": 1, "users": 1},
        "b3": {"severity": 3, "users": 1},
    }
    stats = backlog_stats(bugs)
    assert stats["critical"] == 2
    assert stats["minor"] == 1
    assert stats["major"] == 0


def test_sla_hours():
    assert sla_hours("p0") == 4
    assert sla_hours("p3") == 168
    try:
        sla_hours("p9")
        assert False
    except KeyError:
        pass
