"""اختبارات luna_case_convert — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_case_convert import (
    batch_convert,
    convert,
    detect_case,
    is_camel,
    is_snake,
    to_camel,
    to_constant,
    to_dot,
    to_kebab,
    to_pascal,
    to_snake,
    to_words,
)


def test_detect_cases():
    assert detect_case("myVar") == "camel"
    assert detect_case("MyVar") == "pascal"
    assert detect_case("my_var") == "snake"
    assert detect_case("my-var") == "kebab"
    assert detect_case("MY_VAR") == "upper"
    assert detect_case("") == "unknown"


def test_to_words():
    assert to_words("getUserProfile") == ["get", "user", "profile"]
    assert to_words("XMLHttpRequest") == ["xml", "http", "request"]
    assert to_words("my_var-2") == ["my", "var", "2"]


def test_to_words_empty():
    assert to_words("") == []


def test_to_camel():
    assert to_camel("user_profile_id") == "userProfileId"
    assert to_camel("already-camel-Case") == "alreadyCamelCase"


def test_to_pascal():
    assert to_pascal("user_profile") == "UserProfile"


def test_to_snake():
    assert to_snake("getUserProfile") == "get_user_profile"


def test_to_kebab():
    assert to_kebab("UserProfileID") == "user-profile-id"


def test_to_constant():
    assert to_constant("maxRetryCount") == "MAX_RETRY_COUNT"


def test_to_dot():
    assert to_dot("configValue") == "config.value"


def test_convert_all_targets():
    assert convert("my_var", "camel") == "myVar"
    assert convert("my_var", "pascal") == "MyVar"
    assert convert("my_var", "kebab") == "my-var"
    assert convert("my_var", "constant") == "MY_VAR"
    assert convert("my_var", "dot") == "my.var"


def test_convert_unknown_target():
    try:
        convert("x", "shout")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_batch_convert():
    got = batch_convert(["a_b", "c_d"], "camel")
    assert got == ["aB", "cD"]


def test_roundtrip():
    for identifier in ["getUserProfile", "user_profile", "user-profile"]:
        assert to_snake(to_camel(identifier)) == to_snake(identifier)


def test_predicates():
    assert is_camel("myVar") is True
    assert is_camel("my_var") is False
    assert is_snake("my_var") is True
    assert is_snake("myVar") is False
