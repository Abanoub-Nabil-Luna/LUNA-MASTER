"""اختبارات luna_otp_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_otp_lite import (
    hotp,
    normalize_secret,
    provisioning_uri,
    steam_style,
    totp,
    verify,
    verify_totp,
)

RFC_SECRET = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"


def test_normalize_secret():
    assert normalize_secret("GEZD GN BV") is not None
    try:
        normalize_secret("!!!")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_rfc4226_vectors():
    assert hotp(RFC_SECRET, 0) == "755224"
    assert hotp(RFC_SECRET, 1) == "287082"
    assert hotp(RFC_SECRET, 5) == "254676"
    assert hotp(RFC_SECRET, 9) == "520489"


def test_hotp_digits():
    assert len(hotp(RFC_SECRET, 3, digits=8)) == 8


def test_hotp_bad_digits():
    try:
        hotp(RFC_SECRET, 0, digits=4)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_totp_consistency():
    code1 = totp(RFC_SECRET, now=59, step=30)
    code2 = totp(RFC_SECRET, now=60, step=30)
    assert code1 == hotp(RFC_SECRET, 1)
    assert code2 == hotp(RFC_SECRET, 2)


def test_totp_step_validation():
    try:
        totp(RFC_SECRET, now=0, step=0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_verify_match():
    assert verify(RFC_SECRET, "755224", 0) == 0
    assert verify(RFC_SECRET, "287082", 0, window=1) == 1


def test_verify_miss():
    assert verify(RFC_SECRET, "000000", 0, window=0) is None


def test_verify_totp_true():
    assert verify_totp(RFC_SECRET, hotp(RFC_SECRET, 3), now=3 * 30, step=30) is True


def test_verify_totp_false():
    assert verify_totp(RFC_SECRET, "000000", now=0, step=30) is False


def test_provisioning_uri():
    uri = provisioning_uri(RFC_SECRET, "ahmed@x.com", "Test")
    assert uri.startswith("otpauth://totp/Test:ahmed@x.com")
    assert "secret=GEZD" in uri
    assert "digits=6" in uri


def test_steam_style_format():
    formatted = steam_style(RFC_SECRET, 0, groups=3)
    parts = formatted.split(" ")
    assert len(parts) == 3
    assert all(len(p) == 2 for p in parts)
