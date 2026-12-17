"""اختبارات luna_rot13 — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_rot13 import (
    best_shift,
    bruteforce_rot,
    caesar_decrypt,
    caesar_encrypt,
    is_rot13_palindrome_identity,
    rot13,
    rot18,
    rot47,
    rot5,
    rot_n,
)


def test_rot13_basic():
    assert rot13("Hello") == "Uryyb"
    assert rot13("uryyb") == "hello"


def test_rot13_identity():
    assert rot13(rot13("Attack at dawn!")) == "Attack at dawn!"


def test_rot13_non_alpha_kept():
    assert rot13("a1!؟") == "n1!؟"


def test_rot_n_shift():
    assert rot_n("abc", 1) == "bcd"
    assert rot_n("abc", 0) == "abc"
    assert rot_n("abc", 26) == "abc"
    assert rot_n("xyz", 3) == "abc"


def test_rot5():
    assert rot5("123") == "678"
    assert rot5("9") == "4"
    assert rot5("a9") == "a4"


def test_rot18():
    assert rot18("abc 123") == "nop 678"


def test_rot47():
    assert rot47("!") == "P"
    assert rot47(rot47("A#b")) == "A#b"


def test_bruteforce_contains_original():
    out = bruteforce_rot("the quick brown fox")
    shifts = [r["shift"] for r in out]
    assert 0 in shifts
    target = next(r for r in out if r["shift"] == 0)
    assert target["likely"] is True


def test_best_shift():
    assert best_shift("the quick brown fox") == 0


def test_best_shift_none_for_symbols():
    assert best_shift("12345") is None


def test_caesar_roundtrip():
    encrypted = caesar_encrypt("Secret Message", 7)
    assert caesar_decrypt(encrypted, 7) == "Secret Message"


def test_caesar_bad_key():
    try:
        caesar_encrypt("x", 30)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_rot13_palindrome_identity():
    assert is_rot13_palindrome_identity("NOW") is True
    assert is_rot13_palindrome_identity("hello") is False
