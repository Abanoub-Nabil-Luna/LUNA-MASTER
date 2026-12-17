"""اختبارات luna_decode_ways — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_decode_ways import (
    decode_all_messages,
    decode_single,
    decode_ways,
    encode_letter,
)


def test_ways():
    assert decode_ways("12") == 2
    assert decode_ways("226") == 3
    assert decode_ways("06") == 0
    assert decode_ways("0") == 0
    assert decode_ways("") == 0
    assert decode_ways("11106") == 2


def test_messages():
    assert sorted(decode_all_messages("12")) == ["AB", "L"]
    assert sorted(decode_all_messages("226")) == ["BZ", "VF", "BBF"]
    assert decode_all_messages("06") == []


def test_encode():
    assert encode_letter("a") == 1
    assert encode_letter("Z") == 26


def test_encode_bad():
    try:
        encode_letter("5")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_decode_single():
    assert decode_single(1) == "A"
    assert decode_single(26) == "Z"
    try:
        decode_single(27)
        assert False, "expected ValueError"
    except ValueError:
        pass
