"""اختبارات luna_query_string — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_query_string import (
    add_param,
    build_qs,
    get_param,
    parse_qs,
    parse_qs_flat,
    percent_decode,
    percent_encode,
    remove_param,
)


def test_parse_simple():
    assert parse_qs("a=1&b=2") == {"a": "1", "b": "2"}


def test_parse_leading_question_mark():
    assert parse_qs("?a=1") == {"a": "1"}


def test_parse_duplicates_become_list():
    result = parse_qs("tag=x&tag=y&a=1")
    assert result["tag"] == ["x", "y"]
    assert result["a"] == "1"


def test_parse_empty_and_missing_value():
    assert parse_qs("") == {}
    assert parse_qs("a=&b=2") == {"a": "", "b": "2"}
    assert parse_qs("flag") == {"flag": ""}


def test_parse_encoded_values():
    result = parse_qs("name=%D8%A3%D8%AD%D9%85%D8%AF&city=Cairo%2BNew")
    assert result["name"] == "أحمد"
    assert result["city"] == "Cairo New"


def test_parse_qs_flat_all_lists():
    result = parse_qs_flat("a=1&a=2&b=3")
    assert result == {"a": ["1", "2"], "b": ["3"]}


def test_percent_encode_decode_round_trip():
    for text in ["hello world", "قيمة عربية", "a+b=c&d", "100% sure~"]:
        encoded = percent_encode(text)
        assert percent_decode(encoded) == text


def test_percent_encode_space_plus():
    assert percent_encode("a b", space_plus=True) == "a+b"
    assert percent_encode("a b") == "a%20b"


def test_percent_decode_plus_as_space():
    assert percent_decode("a+b") == "a b"
    assert percent_decode("a+b", plus_space=False) == "a+b"


def test_percent_decode_invalid_kept():
    assert percent_decode("100%") == "100%"
    assert percent_decode("%zz") == "%zz"


def test_build_qs_basic():
    assert build_qs({"a": 1, "b": "x y"}) == "a=1&b=x+y"
    assert build_qs({"a": 1, "b": "x y"}, sort_keys=True) == "a=1&b=x+y"


def test_build_qs_lists_and_bools():
    text = build_qs({"tag": ["x", "y"], "on": True, "off": False, "none": None})
    assert "tag=x" in text
    assert "tag=y" in text
    assert "on=true" in text
    assert "off=false" in text
    assert "none=" in text


def test_round_trip_qs():
    mapping = {"a": "1", "b": ["x", "y"], "n": "قيمة"}
    rebuilt = parse_qs(build_qs(mapping))
    assert rebuilt["a"] == "1"
    assert rebuilt["b"] == ["x", "y"]
    assert rebuilt["n"] == "قيمة"


def test_add_param():
    assert add_param("http://x.com/p", "a", 1) == "http://x.com/p?a=1"
    assert add_param("http://x.com/p?b=2", "a", 1) == "http://x.com/p?b=2&a=1"
    assert add_param("", "a", 1) == "?a=1"


def test_remove_param():
    assert remove_param("http://x.com/p?a=1&b=2", "a") == "http://x.com/p?b=2"
    assert remove_param("http://x.com/p?a=1&a=2&b=3", "a") == "http://x.com/p?b=3"
    assert remove_param("http://x.com/p?a=1", "a") == "http://x.com/p"
    assert remove_param("", "a") == ""


def test_get_param():
    assert get_param("?a=1&b=2", "a") == "1"
    assert get_param("?a=1&a=2", "a") == "1"
    assert get_param("?a=1", "zzz", "dflt") == "dflt"
