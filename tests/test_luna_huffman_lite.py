"""اختبارات luna_huffman_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_huffman_lite import (
    build_huffman_codes,
    char_frequencies,
    compression_ratio_bits,
    decode_bits,
    encode_text,
)


def test_frequencies():
    assert char_frequencies("aab") == {"a": 2, "b": 1}
    assert char_frequencies("") == {}
    assert char_frequencies("aaa") == {"a": 3}


def test_codes_prefix_free():
    text = "abracadabra"
    codes = build_huffman_codes(text)
    code_list = list(codes.values())
    for i in range(len(code_list)):
        for j in range(len(code_list)):
            if i != j:
                assert not code_list[j].startswith(code_list[i])


def test_round_trip():
    for text in ("abracadabra", "mississippi", "hello huffman", "a"):
        encoded, codes = encode_text(text)
        assert decode_bits(encoded, codes) == text


def test_single_char():
    encoded, codes = encode_text("aaaa")
    assert codes == {"a": "0"}
    assert encoded == "0000"


def test_empty():
    assert build_huffman_codes("") == {}
    assert encode_text("")[0] == ""


def test_decode_bad():
    try:
        decode_bits("01", {"a": "0"})
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_ratio():
    assert compression_ratio_bits("") == 0.0
    assert 0 <= compression_ratio_bits("aaab") <= 1.0
