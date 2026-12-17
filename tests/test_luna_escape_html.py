"""اختبارات luna_escape_html — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_escape_html import (
        escape_attr,
        escape_html,
        escape_text_node,
        is_escaped,
        strip_tags,
        unescape_html,
)


def test_escape_html():
        assert escape_html('<b class="x">') == "&lt;b class=&quot;x&quot;&gt;"


def test_escape_amp_first():
        assert escape_html("&lt;") == "&amp;lt;"


def test_unescape_roundtrip():
        original = "<a href='x'>&more</a>"
        assert unescape_html(escape_html(original)) == original


def test_unescape_variants():
        assert unescape_html("&#39;") == "'"
        assert unescape_html("&apos;") == "'"
        assert unescape_html("&nbsp;") == " "


def test_escape_attr_newline():
        assert escape_attr("a\nb") == "a&#10;b"


def test_strip_tags():
        assert strip_tags("<p>hi <b>you</b></p>") == "hi you"
        assert strip_tags("plain") == "plain"


def test_is_escaped():
        assert is_escaped("a &amp; b") is True
        assert is_escaped("a & b") is False


def test_escape_text_node():
        assert escape_text_node("a<b&c") == "a&lt;b&amp;c"
        assert escape_text_node('"keep"') == '"keep"'
