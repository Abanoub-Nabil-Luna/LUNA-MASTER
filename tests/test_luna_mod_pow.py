"""اختبارات luna_mod_pow — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_mod_pow import (
        discrete_log_bruteforce,
        is_probable_prime_fermat,
        mod_pow,
        pow_mod_steps,
)


def test_mod_pow_basic():
        assert mod_pow(2, 10, 1000) == 24
        assert mod_pow(5, 3, 13) == 8
        assert mod_pow(7, 0, 5) == 1


def test_mod_pow_big():
        assert mod_pow(2, 100, 1000000007) == pow(2, 100, 1000000007)


def test_mod_pow_bad_modulus():
        try:
                mod_pow(2, 3, 0)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_pow_steps():
        result, steps = pow_mod_steps(2, 10, 1000)
        assert result == 24
        assert steps >= 4


def test_fermat_primes():
        assert is_probable_prime_fermat(97) is True
        assert is_probable_prime_fermat(91) is False
        assert is_probable_prime_fermat(1) is False


def test_discrete_log():
        assert discrete_log_bruteforce(3, 4, 13) == 3
        assert discrete_log_bruteforce(2, 8, 13) == 3
        assert discrete_log_bruteforce(3, 5, 13) == 8
