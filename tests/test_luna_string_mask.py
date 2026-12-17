"""اختبارات luna_string_mask — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_string_mask import (
        mask_all,
        mask_card,
        mask_email,
        mask_head,
        mask_middle,
        mask_phone,
        mask_tail,
        unmask_preview,
)


def test_mask_tail():
        assert mask_tail("12345678", 4) == "****5678"


def test_mask_tail_bad():
        try:
                mask_tail("123", 5)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_mask_head():
        assert mask_head("12345678", 4) == "1234****"


def test_mask_middle():
        assert mask_middle("12345678", 2) == "12****78"


def test_mask_middle_short():
        try:
                mask_middle("abcd", 3)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_mask_all():
        assert mask_all("abc") == "***"
        assert mask_all("") == ""


def test_mask_email():
        assert mask_email("abuser@example.com") == "ab***@example.com"


def test_mask_email_bad():
        try:
                mask_email("no-at-sign")
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_mask_phone():
        assert mask_phone("01012345678") == "*******5678"


def test_mask_card():
        out = mask_card("4111111111111234")
        assert out == "**** **** **** 1234"


def test_unmask_preview():
        assert unmask_preview("ab***", "abcde") is True
        assert unmask_preview("ab*x*", "abcde") is False
        assert unmask_preview("ab", "abc") is False
