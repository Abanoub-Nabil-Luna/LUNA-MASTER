"""اختبارات luna_vigenere — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_vigenere import (
    average_column_ic,
    coincidence_index,
    decrypt,
    encrypt,
    encrypt_with_numeric_key,
    guess_key_length,
    key_to_numbers,
)


def test_encrypt_basic():
    assert encrypt("ATTACKATDAWN", "LEMON") == "LXFOPVEFRNHR"


def test_decrypt_basic():
    assert decrypt("LXFOPVEFRNHR", "LEMON") == "ATTACKATDAWN"


def test_round_trip_mixed_case():
    text = "Hello, World! 123"
    assert decrypt(encrypt(text, "key"), "key") == text


def test_round_trip_arabic_passthrough():
    text = "مرحبا World"
    assert decrypt(encrypt(text, "K"), "K") == text


def test_empty_key_raises():
    try:
        encrypt("abc", "123")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_numeric_key_round_trip():
    numbers = [3, 1, 4]
    cipher = encrypt_with_numeric_key("attack at dawn", numbers)
    plain = encrypt_with_numeric_key(cipher, [(-n) % 26 for n in numbers])
    assert plain == "attack at dawn"


def test_numeric_key_empty_raises():
    try:
        encrypt_with_numeric_key("abc", [])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_key_to_numbers():
    assert key_to_numbers("LEMON") == [11, 4, 12, 14, 13]
    assert key_to_numbers("AAA") == [0, 0, 0]


def test_coincidence_index_bounds():
    ic = coincidence_index("AABBCC")
    assert 0.0 <= ic <= 1.0
    assert coincidence_index("") == 0.0


def test_ic_english_like_higher():
    english_like = coincidence_index("AAAAABBBBB")
    random_like = coincidence_index("ABCDEF")
    assert english_like >= random_like


def test_average_column_ic_zero_for_short():
    assert average_column_ic("abc", 5) == 0.0


def test_guess_key_length_finds_known():
    plain = "thequickbrownfoxjumpsoverthelazydog" * 3
    cipher = encrypt(plain, "KEYS")
    length, _ic = guess_key_length(cipher, max_length=8)
    assert length in (1, 2, 4, 8)
    assert length == 4
