"""اختبارات luna_extended_gcd — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_extended_gcd import (
        coprime_pair,
        diophantine,
        extended_gcd,
        gcd_of,
        modular_inverse,
        solve_linear_congruence,
)


def test_extended_gcd_identity():
        g, x, y = extended_gcd(240, 46)
        assert g == 2
        assert 240 * x + 46 * y == g


def test_extended_gcd_zero():
        g, x, y = extended_gcd(0, 5)
        assert g == 5
        assert x == 0 and y == 1


def test_gcd_of():
        assert gcd_of(48, 18) == 6
        assert gcd_of(17, 5) == 1


def test_modular_inverse():
        assert modular_inverse(3, 11) == 4
        assert (3 * 4) % 11 == 1


def test_modular_inverse_missing():
        try:
                modular_inverse(4, 8)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_linear_congruence():
        assert solve_linear_congruence(3, 4, 7) == 6
        assert (3 * 6) % 7 == 4


def test_linear_congruence_none():
        assert solve_linear_congruence(2, 1, 4) is None


def test_diophantine():
        result = diophantine(4, 6, 2)
        assert result is not None
        x, y = result
        assert 4 * x + 6 * y == 2


def test_diophantine_none():
        assert diophantine(4, 6, 3) is None


def test_coprime_pair():
        assert coprime_pair(9, 10) is True
        assert coprime_pair(9, 12) is False
