"""اختبارات البصمات: موضعية حتمية، Luhn قياسي، وتحقق مقترن."""

import pytest

from modules.core.luna_checksums import (
    ChecksumError,
    attach_luhn,
    luhn_check_digit,
    luhn_valid,
    positional_checksum,
    verify_checksum,
)


# -- البصمة الموضعية ----------------------------------------------------------

def test_positional_checksum_deterministic_and_positional():
    first = positional_checksum("أحمد")
    assert first == positional_checksum("أحمد")
    assert first != positional_checksum("دمحأ")   # الموقع يغيّر البصمة
    assert len(first) == 4 and first.isdigit()


def test_checksum_validation_codes():
    with pytest.raises(ChecksumError) as empty:
        positional_checksum("   ")
    assert empty.value.code == "empty_text"
    with pytest.raises(ChecksumError) as too_long:
        positional_checksum("س" * 10_001)
    assert too_long.value.code == "text_too_long"
    with pytest.raises(ChecksumError) as bad_digest:
        verify_checksum("نص", "12")
    assert bad_digest.value.code == "checksum_invalid"
    with pytest.raises(ChecksumError) as not_digits:
        verify_checksum("نص", "abcd")
    assert not_digits.value.code == "checksum_invalid"


def test_verify_pair_roundtrip():
    digest = positional_checksum("تقرير موثق")
    assert verify_checksum("تقرير موثق", digest) is True
    assert verify_checksum("تقرير معدّل", digest) is False


# -- Luhn ---------------------------------------------------------------------

def test_luhn_known_values():
    # مثال المواصفة القياسي: 79927398713 صالح.
    assert luhn_valid("79927398713") is True
    assert luhn_check_digit("7992739871") == 3
    assert attach_luhn("7992739871") == "79927398713"


def test_luhn_rejects_bad_check_digit():
    assert luhn_valid("79927398714") is False


def test_luhn_validation_codes():
    with pytest.raises(ChecksumError) as letters:
        luhn_valid("12ab")
    assert letters.value.code == "number_invalid"
    with pytest.raises(ChecksumError) as short:
        luhn_valid("5")
    assert short.value.code == "length_invalid"
    with pytest.raises(ChecksumError) as long_body:
        luhn_check_digit("9" * 19)
    assert long_body.value.code == "length_invalid"
    with pytest.raises(ChecksumError) as wrong_type:
        luhn_valid(5)  # type: ignore[arg-type]
    assert wrong_type.value.code == "number_invalid"


def test_attach_luhn_roundtrip():
    full = attach_luhn("123456")
    assert luhn_valid(full) is True
    assert full == "123456" + str(luhn_check_digit("123456"))
