"""اختبارات luna_iban_check — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_iban_check import (
    build,
    country_of,
    format_groups,
    generate_check_digits,
    mask,
    mod97_check,
    strip_format,
    validate,
    validate_structure,
)


def test_strip_format():
    assert strip_format(" eg38 0019-0005 ") == "EG3800190005000000000263530001"[:12]


def test_structure_egypt():
    iban = "EG3800190005000000000263530001"
    assert validate_structure(iban) is True
    assert validate_structure("XX" + iban[2:]) is False


def test_structure_wrong_length():
    assert validate_structure("EG3800190005") is False


def test_structure_bad_chars():
    assert validate_structure("3G3800190005000000000263530001") is False


def test_mod97_known_valid():
    assert mod97_check("GB82WEST12345698765432") is True
    assert mod97_check("GB00WEST12345698765432") is False


def test_validate_loose():
    assert validate("GB82WEST12345698765432") is True
    assert validate("") is False
    assert validate(None if False else "12") is False


def test_generate_check_digits():
    assert generate_check_digits("GB", "WEST12345698765432") == "82"


def test_build_roundtrip():
    iban = build("GB", "WEST12345698765432")
    assert iban == "GB82WEST12345698765432"
    assert mod97_check(iban) is True


def test_build_unknown_country():
    try:
        build("ZZ", "SOMEBBAN123456")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_build_bad_bban():
    try:
        build("GB", "BAD BBAN!")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_country_of():
    assert country_of("GB82WEST12345698765432") == "GB"
    assert country_of("") is None


def test_format_groups():
    assert format_groups("GB82WEST12345698765432") == "GB82 WEST1 2345 6987 6543 2"


def test_mask():
    assert mask("GB82WEST12345698765432") == "****************3432"
    try:
        mask("GB82", visible_last=10)
        assert False, "expected ValueError"
    except ValueError:
        pass
