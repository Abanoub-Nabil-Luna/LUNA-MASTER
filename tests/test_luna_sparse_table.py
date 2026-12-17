"""اختبارات luna_sparse_table — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sparse_table import SparseTable, range_max, range_min


def test_min():
    values = [5, 2, 8, 1, 9, 3]
    table = SparseTable(values)
    assert table.query(0, 5) == 1
    assert table.query(1, 3) == 1
    assert table.query(4, 5) == 3
    assert table.query(0, 0) == 5
    assert len(table) == 6


def test_max():
    values = [1, 7, 3, 4, 9]
    table = SparseTable(values, op="max")
    assert table.query(0, 4) == 9
    assert table.query(0, 2) == 7
    assert table.query(3, 4) == 9


def test_gcd():
    values = [12, 18, 24, 36]
    table = SparseTable(values, op="gcd")
    assert table.query(0, 3) == 6
    assert table.query(1, 2) == 6
    assert table.query(2, 3) == 12


def test_bad():
    try:
        SparseTable([1, 2], op="sum")
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        SparseTable([1, 2]).query(0, 5)
        assert False, "expected IndexError"
    except IndexError:
        pass


def test_batches():
    assert range_min([3, 1, 2], [(0, 1), (0, 2)]) == [1, 1]
    assert range_max([3, 1, 2], [(0, 1), (1, 2)]) == [3, 2]
