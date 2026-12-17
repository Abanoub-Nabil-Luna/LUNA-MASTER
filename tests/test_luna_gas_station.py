"""اختبارات luna_gas_station — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_gas_station import (
    can_complete_circuit,
    circuit_balance,
    min_refuel_stops,
    total_cost,
)


def test_circuit():
    assert can_complete_circuit([1, 2, 3, 4, 5], [3, 4, 5, 1, 2]) == 3
    assert can_complete_circuit([2, 3, 4], [3, 4, 3]) == -1
    assert can_complete_circuit([5], [4]) == 0
    assert can_complete_circuit([], []) == -1


def test_balance():
    assert circuit_balance([1, 2, 3, 4, 5], [3, 4, 5, 1, 2], 3) is True
    assert circuit_balance([2, 3, 4], [3, 4, 3], 0) is False


def test_balance_bad():
    try:
        circuit_balance([1], [1], 5)
        assert False, "expected IndexError"
    except IndexError:
        pass


def test_refuel():
    assert min_refuel_stops(1, 1, []) == 0
    assert min_refuel_stops(100, 1, [[10, 100]]) == -1
    assert min_refuel_stops(100, 10, [[10, 60], [20, 30], [30, 30], [60, 40]]) == 2


def test_total():
    gained, spent = total_cost([3, 2], [2, 2], 0, 4)
    assert gained == 10
    assert spent == 8


def test_bad_lengths():
    try:
        can_complete_circuit([1], [1, 2])
        assert False, "expected ValueError"
    except ValueError:
        pass
