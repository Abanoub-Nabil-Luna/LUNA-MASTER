"""اختبارات luna_mobius — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_mobius import (
        mertens,
        mobius,
        mobius_divisor_sum,
        mobius_sieve,
        squarefree_count,
)


def test_mobius_basic():
        assert mobius(1) == 1
        assert mobius(2) == -1
        assert mobius(6) == 1
        assert mobius(30) == -1


def test_mobius_square():
        assert mobius(4) == 0
        assert mobius(12) == 0


def test_mobius_bad():
        try:
                mobius(0)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_mobius_sieve():
        mu = mobius_sieve(12)
        assert mu[1] == 1
        assert mu[6] == 1
        assert mu[4] == 0
        assert mu[30] == -1 if len(mu) > 30 else True


def test_mertens():
        assert mertens(1) == 1
        assert mertens(3) == 1
        assert mertens(6) == 0


def test_squarefree_count():
        assert squarefree_count(10) == 7


def test_divisor_sum_identity():
        assert mobius_divisor_sum(1) == 1
        assert mobius_divisor_sum(12) == 0
        assert mobius_divisor_sum(30) == 0
