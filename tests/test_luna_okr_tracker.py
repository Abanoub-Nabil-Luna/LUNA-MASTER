"""اختبارات luna_okr_tracker — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_okr_tracker import (
    average_quarter,
    key_progress,
    objective_progress,
    objective_status,
    quarter_report,
)


def test_key_progress():
    assert key_progress(50, 100) == 50.0
    assert key_progress(120, 100) == 100.0
    assert key_progress(-5, 100) == 0.0
    try:
        key_progress(10, 0)
        assert False
    except ValueError:
        pass


def test_objective_progress():
    assert objective_progress([50.0, 70.0]) == 60.0
    try:
        objective_progress([])
        assert False
    except ValueError:
        pass


def test_objective_status():
    assert objective_status(80) == "on_track"
    assert objective_status(50) == "at_risk"
    assert objective_status(20) == "behind"
    try:
        objective_status(120)
        assert False
    except ValueError:
        pass


def test_quarter_report():
    objectives = {"o1": 80.0, "o2": 20.0}
    report = quarter_report(objectives)
    assert report["o1"]["status"] == "on_track"
    assert report["o2"]["status"] == "behind"
    try:
        quarter_report({})
        assert False
    except ValueError:
        pass


def test_average_quarter():
    report = {"o1": {"progress": 80.0}, "o2": {"progress": 60.0}}
    assert average_quarter(report) == 70.0
