"""اختبارات luna_caesar_cipher — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_caesar_cipher import (
    chi_squared_score,
    crack,
    decrypt,
    encrypt,
    frequency_map,
    rot13,
    shift_range,
)


def test_encrypt_basic():
    assert encrypt("abc", 3) == "def"
    assert encrypt("XYZ", 3) == "ABC"


def test_encrypt_wraps_and_keeps_case():
    assert encrypt("Hello, World!", 5) == "Mjqqt, Btwqi!"


def test_encrypt_non_alpha_untouched():
    assert encrypt("a1b2!", 3) == "d1e2!"


def test_encrypt_digits_option():
    assert encrypt("123", 3, include_digits=True) == "456"


def test_encrypt_negative_shift():
    assert encrypt("def", -3) == "abc"


def test_decrypt_round_trip():
    for shift in [0, 1, 5, 13, 25]:
        text = "The quick brown Fox 42"
        assert decrypt(encrypt(text, shift), shift) == text


def test_rot13_known():
    assert rot13("Hello") == "Uryyb"
    assert rot13(rot13("Hello")) == "Hello"


def test_chi_squared_lower_for_english():
    english = chi_squared_score("the quick brown fox jumps over the lazy dog")
    gibberish = chi_squared_score("zzz qqq xxx jjj vvv kkk")
    assert english < gibberish


def test_chi_squared_empty_inf():
    assert chi_squared_score("123") == float("inf")


def test_crack_recovers_shift():
    plain = "attack at dawn with the full force of the legion"
    cipher = encrypt(plain, 11)
    shift, recovered = crack(cipher)
    assert recovered == plain
    assert shift == 11


def test_shift_range():
    results = shift_range("ab", 0, 2)
    assert results[0] == (0, "ab")
    assert results[1] == (1, "bc")
    assert results[2] == (2, "cd")


def test_frequency_map():
    freq = frequency_map("aab")
    assert freq["A"] == 66.66666666666666 or abs(freq["A"] - 66.6667) < 1e-3
    assert freq["B"] == 33.33333333333333 or abs(freq["B"] - 33.3333) < 1e-3
    assert frequency_map("123") == {}
