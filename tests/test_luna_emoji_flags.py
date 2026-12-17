"""اختبارات luna_emoji_flags — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_emoji_flags import (
    by_name,
    code_points,
    count_emoji,
    country_of_flag,
    find_emoji,
    flag_of,
    is_emoji,
    spacing_fix,
    strip_emoji,
)


def test_flag_of():
    assert flag_of("EG") == "\U0001F1EA\U0001F1EC"
    assert flag_of("us") == "\U0001F1FA\U0001F1F8"


def test_flag_of_invalid():
    for bad in ["", "E", "EGY", "12"]:
        try:
            flag_of(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_country_of_flag_roundtrip():
    for code in ["EG", "US", "SA", "DE"]:
        assert country_of_flag(flag_of(code)) == code


def test_country_of_flag_invalid():
    try:
        country_of_flag("EG")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_code_points():
    assert code_points("A") == ["U+0041"]
    assert code_points("أ") == ["U+0623"]


def test_is_emoji():
    assert is_emoji("😀") is True
    assert is_emoji("A") is False


def test_by_name():
    assert by_name("fire") == "🔥"
    assert by_name("FIRE") == "🔥"
    assert by_name("nope") is None


def test_find_emoji():
    out = find_emoji("نجاح ✅ وسريع 🚀")
    assert sorted(out) == ["check", "rocket"]


def test_strip_emoji():
    assert strip_emoji("تم ✅") == "تم "


def test_count_emoji():
    assert count_emoji("🔥🔥⭐") == 3
    assert count_emoji("لا شيء") == 0


def test_spacing_fix():
    out = spacing_fix("نص🔥آخر")
    assert " 🔥 " in out
    assert out == "نص 🔥 آخر"
