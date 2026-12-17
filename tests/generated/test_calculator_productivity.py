"""Tests for the productivity calculator."""

import pytest

from modules.generated.productivity.calculator_productivity import Breakdown, what_if, priority_score


def test_basic_computation():
    result = priority_score(1000)
    assert isinstance(result, Breakdown)
    assert all(v >= 0 for v in result.values())


def test_rejects_negative():
    with pytest.raises(ValueError):
        priority_score(-5)


def test_zero_is_safe():
    assert priority_score(0)


def test_breakdown_total_tracks_input():
    result = priority_score(900)
    assert abs(result.total - 900) < 0.05


def test_what_if_positive_and_negative():
    assert what_if(200, 10) == 220.0
    assert what_if(200, -50) == 100.0


def test_what_if_rejects_negative_base():
    with pytest.raises(ValueError):
        what_if(-1, 10)
