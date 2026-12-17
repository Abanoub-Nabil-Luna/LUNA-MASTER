"""اختبارات luna_pell_equation — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_pell_equation import (
        continued_fraction_sqrt,
        convergent,
        pell_check,
        pell_values_table,
        solve_pell,
)


def test_cf_sqrt2():
        terms = continued_fraction_sqrt(2, 6)
        assert terms[0] == 1
        assert all(term == 2 for term in terms[1:])


def test_cf_sqrt3():
        terms = continued_fraction_sqrt(3, 8)
        assert terms[0] == 1
        assert terms[1] == 1
        assert terms[2] == 2


def test_cf_perfect_square():
        try:
                continued_fraction_sqrt(9)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_convergent():
        terms = continued_fraction_sqrt(2, 4)
        x, y = convergent(terms, 2)
        assert (x, y) == (3, 2)


def test_solve_pell_classic():
        assert solve_pell(2) == (3, 2)
        assert solve_pell(3) == (2, 1)
        x, y = solve_pell(61)
        assert pell_check(x, y, 61)


def test_solve_pell_bad():
        try:
                solve_pell(16)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_table():
        out = pell_values_table(2, 3)
        assert out[0] == (3, 2)
        assert pell_check(*out[1], 2)
        assert pell_check(*out[2], 2)
