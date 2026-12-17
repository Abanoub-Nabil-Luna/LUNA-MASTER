"""اختبارات luna_apply_discount — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_apply_discount import (
    apply_discount,
    bulk_discount,
    price_ladder,
    split_bill,
    total_after_tax,
)


def test_apply():
    assert apply_discount(100, 25) == 75.0
    assert apply_discount(100, 0) == 100.0
    assert apply_discount(33.33, 50) == 16.67


def test_apply_errors():
    try:
        apply_discount(-1, 10)
        assert False
    except ValueError:
        pass
    try:
        apply_discount(100, 150)
        assert False
    except ValueError:
        pass


def test_bulk():
    tiers = [(5, 5), (10, 10), (20, 15)]
    assert bulk_discount(100, 1, tiers) == 100.0
    assert bulk_discount(100, 5, tiers) == 95.0
    assert bulk_discount(100, 25, tiers) == 85.0


def test_tax():
    assert total_after_tax(100, 15) == 115.0
    assert total_after_tax(10, 0) == 10.0


def test_split():
    assert split_bill(100, 4) == 25.0
    assert split_bill(100, 4, tip_percent=10) == 27.5
    try:
        split_bill(100, 0)
        assert False
    except ValueError:
        pass


def test_ladder():
    assert price_ladder(100, [10, -10]) == [110.0, 99.0]
    assert price_ladder(100, []) == []
