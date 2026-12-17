"""اختبارات luna_credit_card — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_credit_card import (
    anonymize,
    bin_of,
    card_type,
    cvv_length,
    expiry_valid,
    issuer_hint,
    normalize,
    pretty_card,
    validate_card,
)


def test_normalize():
    assert normalize("4111-1111-1111-1111") == "4111111111111111"


def test_card_type():
    assert card_type("4111111111111111") == "visa"
    assert card_type("378282246310005") == "amex"
    assert card_type("5555555555554444") == "mastercard"
    assert card_type("6011111111111117") == "discover"
    assert card_type("3530111333300000") == "jcb"
    assert card_type("1234567890123456") == "unknown"


def test_card_type_empty():
    try:
        card_type("")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_validate_card():
    ok, kind, reason = validate_card("4111111111111111")
    assert ok is True and kind == "visa" and reason == "ok"
    ok2, kind2, reason2 = validate_card("4111111111111112")
    assert ok2 is False and reason2 == "failed luhn"


def test_validate_card_too_short():
    ok, kind, reason = validate_card("4111")
    assert ok is False and reason == "too short"


def test_expiry_valid():
    assert expiry_valid(12, 2030) is True
    assert expiry_valid(1, 2020) is False
    assert expiry_valid(6, 2024, current_year=2024, current_month=6) is True
    assert expiry_valid(5, 2024, current_year=2024, current_month=6) is False
    assert expiry_valid(13, 2030) is False
    assert expiry_valid(6, 30) is True


def test_cvv_length():
    assert cvv_length("visa") == 3
    assert cvv_length("amex") == 4
    assert cvv_length("zzz") is None


def test_bin_of():
    assert bin_of("4111111111111111") == "411111"


def test_bin_too_short():
    try:
        bin_of("411")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_issuer_hint():
    assert issuer_hint("411111") == "visa-network"
    assert issuer_hint("555555") == "mastercard-network"
    assert issuer_hint("999999") == "other"


def test_pretty_card():
    assert pretty_card("4111111111111111") == "4111-1111-1111-1111"
    assert pretty_card("378282246310005") == "3782-822463-10005"


def test_anonymize():
    assert anonymize("4111111111111111").startswith("4111")
    assert anonymize("4111111111111111").endswith("1111")
    assert "*" in anonymize("4111111111111111")
