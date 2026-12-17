"""اختبارات luna_sparse_table_min — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sparse_table_min import (
    SparseTable,
    build_log_table,
    max_sparse_query,
    rmq_bruteforce,
)


def test_log_table():
    logs = build_log_table(8)
    assert logs[:5] == [0, 0, 1, 1, 2]
    assert logs[8] == 3


def test_query():
    table = SparseTable([5, 2, 8, 1, 9])
    assert table.query(0, 4) == 1
    assert table.query(0, 1) == 2
    assert table.query(2, 2) == 8
    assert table.query(3, 4) == 1


def test_errors():
    table = SparseTable([1])
    try:
        table.query(0, 5)
        assert False
    except IndexError:
        pass
    empty = SparseTable([])
    try:
        empty.query(0, 0)
        assert False
    except IndexError:
        pass


def test_bruteforce_match():
    values = [7, 3, 9, 1, 4, 6]
    table = SparseTable(values)
    for left in range(len(values)):
        for right in range(left, len(values)):
            assert table.query(left, right) == rmq_bruteforce(values, left, right)


def test_max_query():
    assert max_sparse_query([1, 5, 3], 0, 2) == 5

