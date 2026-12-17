"""Tests for the health calculator."""

import pytest

from modules.generated.health.calculator_health import Breakdown, what_if, hydration_target


def test_basic_computation():
    result = hydration_target(1000)
    assert isinstance(result, Breakdown)
    assert all(v >= 0 for v in result.values())


def test_rejects_negative():
    with pytest.raises(ValueError):
        hydration_target(-5)


def test_zero_is_safe():
    assert hydration_target(0)


def test_breakdown_total_tracks_input():
    result = hydration_target(900)
    assert abs(result.total - 900) < 0.05


def test_what_if_positive_and_negative():
    assert what_if(200, 10) == 220.0
    assert what_if(200, -50) == 100.0


def test_what_if_rejects_negative_base():
    with pytest.raises(ValueError):
        what_if(-1, 10)
