"""اختبارات luna_tournament_winner — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_tournament_winner import (
    apply_results,
    round_robin_fixtures,
    standings,
    win_rate,
    winner,
)


def test_points():
    teams = ["a", "b"]
    points, wins, losses = apply_results(teams, [("a", "b", 1)])
    assert points == {"a": 3, "b": 0}
    assert wins == {"a": 1, "b": 0}
    assert losses == {"a": 0, "b": 1}


def test_standings():
    teams = ["a", "b", "c"]
    results = [("a", "b", 1), ("b", "c", 1), ("a", "c", 0)]
    order = standings(teams, results)
    assert order[0] == "c"
    assert winner(teams, results) == "c"


def test_tie_break_by_name():
    teams = ["b", "a"]
    results = [("a", "b", 1), ("b", "a", 0)]
    order = standings(teams, results)
    assert order == ["a", "b"]


def test_fixtures():
    fixtures = round_robin_fixtures(["x", "y", "z"])
    assert len(fixtures) == 3
    assert ("x", "y") in fixtures


def test_win_rate():
    teams = ["a", "b"]
    results = [("a", "b", 1), ("a", "b", 1)]
    rates = win_rate(teams, results)
    assert rates == {"a": 1.0, "b": 0.0}


def test_unknown_team():
    try:
        apply_results(["a"], [("a", "z", 1)])
        assert False
    except KeyError:
        pass
