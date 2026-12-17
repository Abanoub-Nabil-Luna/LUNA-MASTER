"""اختبارات luna_xor_cipher — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_xor_cipher import (
    decrypt_base64ish,
    decrypt_bytes,
    decrypt_hex,
    decrypt_text,
    encrypt,
    encrypt_base64ish,
    encrypt_hex,
    rolling_key_xor,
    xor_bytes,
    xor_two_buffers,
)


def test_xor_self_inverse():
    data = b"hello world"
    key = b"key"
    assert xor_bytes(xor_bytes(data, key), key) == data


def test_encrypt_returns_bytes():
    out = encrypt("مرحبا", "مفتاح")
    assert isinstance(out, bytes)
    assert len(out) == len("مرحبا".encode("utf-8"))


def test_decrypt_text():
    cipher = encrypt("نص عربي للتشفير", "مفتاح")
    assert decrypt_text(cipher, "مفتاح") == "نص عربي للتشفير"


def test_wrong_key_gives_garbage():
    cipher = encrypt("secret message", "right-key")
    wrong = decrypt_text(cipher, "wrong-key")
    assert wrong != "secret message"


def test_empty_key_raises():
    try:
        xor_bytes(b"data", b"")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_hex_round_trip():
    cipher_hex = encrypt_hex("Hello XOR", "secret")
    assert decrypt_hex(cipher_hex, "secret") == "Hello XOR"


def test_hex_alphabet_only():
    cipher_hex = encrypt_hex("abc", "k")
    assert all(c in "0123456789abcdef" for c in cipher_hex)


def test_base64ish_round_trip():
    numbers = encrypt_base64ish("قائمة أرقام", "مفتاح")
    assert all(isinstance(n, int) for n in numbers)
    assert decrypt_base64ish(numbers, "مفتاح") == "قائمة أرقام"


def test_rolling_key_xor_round_trip():
    def key_fn(i):
        return (i * 7 + 3) % 256

    data = "دفق متدفق"
    cipher = rolling_key_xor(data, key_fn)
    restored = rolling_key_xor(cipher.decode("latin-1"), key_fn)
    assert restored == data.encode("utf-8")


def test_xor_two_buffers():
    assert xor_two_buffers(b"\x00\xff", b"\xff\x00") == b"\xff\xff"
    assert xor_two_buffers(b"abc", b"abcdef") == xor_two_buffers(b"abc", b"abcde")


def test_unicode_key():
    cipher = encrypt("نص", "م")
    assert decrypt_text(cipher, "م") == "نص"
