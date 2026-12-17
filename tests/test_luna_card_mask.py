"""اختبارات luna_card_mask — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_card_mask import (
    brand_label,
    digits_only,
    detect_network,
    format_grouped,
    luhn_valid,
    mask,
    mask_with_brand,
    redact_logs,
)


def test_luhn_valid():
    assert luhn_valid("4532015112830366") is True
    assert luhn_valid("4532015112830367") is False
    assert luhn_valid("79927398713") is True


def test_luhn_short_invalid():
    assert luhn_valid("7") is False
    assert luhn_valid("") is False


def test_digits_only():
    assert digits_only("4532 0151 1283 0366") == "4532015112830366"
    assert digits_only("abc") == ""


def test_detect_network():
    assert detect_network("4532015112830366") == "visa"
    assert detect_network("5105105105105100") == "mastercard"
    assert detect_network("378282246310005") == "amex"
    assert detect_network("6011111111111117") == "discover"
    assert detect_network("123456") == "unknown"


def test_mask_default():
    assert mask("4532015112830366") == "************0366"


def test_mask_custom_visible():
    assert mask("4532015112830366", visible_last=6) == "**********330366"
    assert mask("4532015112830366", visible_last=0) == "****************"


def test_mask_grouped():
    assert mask("4532015112830366", keep_groups=True) == "****-****-****-0366"


def test_mask_errors():
    for bad_kwargs in [{"visible_last": -1}, {"visible_last": 20}]:
        try:
            mask("4532015112830366", **bad_kwargs)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_mask_amex():
    out = mask_with_brand("378282246310005")
    assert out.endswith("10005")
    assert out.count("*") == 11


def test_brand_labels():
    assert brand_label("4111111111111111") == "فيزا"
    assert brand_label("999") == "غير معروفة"


def test_redact_logs():
    text = "دفع ببطاقة 4532015112830366 اليوم"
    out = redact_logs(text)
    assert "4532015112830366" not in out
    assert "0366" in out


def test_redact_ignores_non_card():
    text = "رقم الطلب 12345 غير حساس"
    assert redact_logs(text) == text


def test_format_grouped():
    assert format_grouped("4532015112830366") == "4532-0151-1283-0366"
