"""اختبارات luna_tokenizer_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_tokenizer_lite import (
    camel_split,
    char_grams,
    code_tokens,
    count_tokens,
    kebab_split,
    n_grams_from_tokens,
    search_terms,
    sentences,
    snake_split,
    to_camel,
    to_snake,
    types,
    words,
)


def test_words():
    assert words("مرحبا بالعالم") == ["مرحبا", "بالعالم"]
    assert words("hello world 42") == ["hello", "world", "42"]


def test_words_no_numbers():
    assert words("abc 123", keep_numbers=False) == ["abc"]


def test_words_empty():
    assert words("") == []


def test_sentences():
    got = sentences("أول جملة. ثانية! ثالثة؟")
    assert got == ["أول جملة.", "ثانية!", "ثالثة؟"]


def test_sentences_empty():
    assert sentences("") == []


def test_code_tokens():
    assert code_tokens("x = foo(12);") == ["x", "=", "foo", "(", "12", ")", ";"]


def test_code_tokens_floats():
    assert code_tokens("y=3.5") == ["y", "=", "3.5"]


def test_search_terms():
    assert search_terms("The Cat and cat", min_length=3) == ["the", "cat", "and", "cat"]


def test_search_terms_min_length():
    assert search_terms("a ab abc", min_length=2) == ["ab", "abc"]


def test_search_terms_bad_min():
    try:
        search_terms("x", min_length=0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_n_grams_from_tokens():
    assert n_grams_from_tokens(["a", "b", "c"], 2) == [("a", "b"), ("b", "c")]
    assert n_grams_from_tokens(["a"], 2) == []


def test_n_grams_bad_n():
    try:
        n_grams_from_tokens(["a"], 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_char_grams():
    assert char_grams("abcd", 2) == ["ab", "bc", "cd"]


def test_camel_split():
    assert camel_split("getHTTPResponse2") == ["get", "http", "response", "2"]
    assert camel_split("simple") == ["simple"]


def test_snake_kebab():
    assert snake_split("user_profile_id") == ["user", "profile", "id"]
    assert kebab_split("main-header-bar") == ["main", "header", "bar"]


def test_case_builders():
    assert to_camel(["user", "profile"]) == "userProfile"
    assert to_snake(["User", "Profile"]) == "user_profile"


def test_to_camel_empty():
    assert to_camel([]) == ""


def test_count_tokens():
    assert count_tokens("واحد اثنان ثلاثة") == 3


def test_types():
    assert types(["hello", "42", "!"]) == ["word", "number", "punct"]
