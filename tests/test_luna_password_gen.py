"""اختبارات luna_password_gen — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_password_gen import (
    batch_generate,
    entropy_bits,
    generate,
    generate_pin,
    has_common_pattern,
    passphrase,
    strength,
    strength_label,
)


def test_generate_length_and_classes():
    password = generate(16)
    assert len(password) == 16
    assert any(c.islower() for c in password)
    assert any(c.isupper() for c in password)
    assert any(c.isdigit() for c in password)
    assert any(not c.isalnum() for c in password)


def test_generate_short_rejected():
    try:
        generate(3)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_generate_exclude_ambiguous():
    for _ in range(10):
        password = generate(20, exclude_ambiguous=True)
        assert not any(ch in "O0oIl1|" for ch in password)


def test_generate_lowercase_only():
    password = generate(12, use_upper=False, use_digits=False, use_symbols=False)
    assert password.islower()


def test_passphrase():
    phrase = passphrase(4, separator="-")
    assert len(phrase.split("-")) == 4


def test_passphrase_custom_list():
    phrase = passphrase(3, separator="+", wordlist=["واحد", "اثنان", "ثلاثة"])
    parts = phrase.split("+")
    assert len(parts) == 3
    assert set(parts) <= {"واحد", "اثنان", "ثلاثة"}


def test_passphrase_too_few():
    try:
        passphrase(1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_strength_scale():
    assert strength("") == 0
    assert strength("abcdefgh") == 1
    assert strength("Abcdefg1!") >= 2
    assert strength("Abcdefgh123!@#") == 4


def test_strength_labels():
    assert strength_label("") == "ضعيفة جدًا"
    assert strength_label("Abcdefgh123!@#") == "قوية جدًا"


def test_entropy_bits():
    assert entropy_bits("") == 0.0
    assert entropy_bits("abcdefgh") == 8 * 5  # log2(26)≈4.7 → 37.6؟ حقيقيًا أقل
    low = entropy_bits("aaaaaaaa")
    high = entropy_bits("Ab3!xyZ9@#")
    assert high > low


def test_common_patterns():
    assert has_common_pattern("mypassword123") is True
    assert has_common_pattern("Tr0ub4dor&3xq") is False


def test_generate_pin():
    pin = generate_pin(6)
    assert len(pin) == 6
    assert pin.isdigit()


def test_generate_pin_bounds():
    try:
        generate_pin(3)
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        generate_pin(20)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_batch_generate_unique():
    got = batch_generate(5, length=16)
    assert len(got) == 5
    assert len(set(got)) == 5


def test_batch_generate_bad_count():
    try:
        batch_generate(0)
        assert False, "expected ValueError"
    except ValueError:
        pass
