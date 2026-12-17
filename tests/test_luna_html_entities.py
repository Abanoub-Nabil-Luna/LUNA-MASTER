"""اختبارات luna_html_entities — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_html_entities import (
    escape,
    escape_all_named,
    named_count,
    numeric_escape,
    strip_entities_to_text,
    unescape,
)


def test_unescape_named_basics():
    assert unescape("&amp;") == "&"
    assert unescape("&lt;p&gt;") == "<p>"
    assert unescape("&quot; quoted &apos;") == "\" quoted '"


def test_unescape_numeric_decimal_and_hex():
    assert unescape("&#65;") == "A"
    assert unescape("&#x41;") == "A"
    assert unescape("&#x627;") == "ا"
    assert unescape("&#1602;") == "ق"


def test_unescape_unknown_left_as_is():
    assert unescape("&notareal;") == "&notareal;"
    assert unescape("amp") == "amp"
    assert unescape("&") == "&"


def test_unescape_malformed_numeric():
    assert unescape("&#xZZ;") == "&#xZZ;"
    assert unescape("&#;") == "&#;"


def test_unescape_mixed_text():
    text = "5 &lt; 6 &amp; 7 &gt; 3"
    assert unescape(text) == "5 < 6 & 7 > 3"


def test_escape_basics():
    assert escape("a & b") == "a &amp; b"
    assert escape("<tag>") == "&lt;tag&gt;"
    assert escape('say "hi"') == "&quot;say hi&quot;"
    assert escape("it's", quote=False) == "it's"


def test_escape_unescape_round_trip():
    for text in ['a&b<c>"d"\'e\'', "plain", "100%"]:
        assert unescape(escape(text)) == text


def test_escape_all_named():
    out = escape_all_named("© 2026 — الشركة")
    assert "&copy;" in out
    assert "&mdash;" in out
    plain = unescape(out)
    assert plain == "© 2026 — الشركة"


def test_numeric_escape():
    assert numeric_escape("ab") == "ab"
    assert numeric_escape("ab", skip_ascii=False) == "&#97;&#98;"
    assert numeric_escape("أ") == "&#1571;"


def test_strip_entities_to_text():
    text = "<p>النص &amp; الوسم</p>"
    assert strip_entities_to_text(text) == "النص & الوسم"


def test_named_count():
    assert named_count("&amp;&lt;&gt;") == 3
    assert named_count("&notareal;") == 0
    assert named_count("plain") == 0


def test_nbsp():
    assert unescape("a&nbsp;b") == "a\u00a0b"
