"""اختبارات luna_html_tag_strip — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_html_tag_strip import (
    extract_images,
    extract_links,
    has_tag,
    remove_tag,
    strip_tags,
    strip_to_text,
)


def test_strip_simple():
    assert strip_tags("<p>مرحبا</p>") == "مرحبا"
    assert strip_tags("<b>bold</b> plain") == "bold plain"


def test_strip_keeps_newlines_between_blocks():
    html = "<p>أولى</p><p>ثانية</p>"
    assert strip_tags(html) == "أولى\nثانية"


def test_strip_no_newlines_mode():
    html = "<p>أولى</p><p>ثانية</p>"
    assert strip_tags(html, keep_newlines=False) == "أولى ثانية"


def test_strip_attributes_and_case():
    html = '<DIV CLASS="x">نص</DIV>'
    assert strip_tags(html) == "نص"


def test_strip_malformed_unclosed():
    assert strip_tags("before <div after") == "before"
    assert strip_tags("no tags at all") == "no tags at all"


def test_strip_to_text_single_line():
    html = "<div>سطر<br>أول</div> <span>ثانٍ</span>"
    text = strip_to_text(html)
    assert "\n" not in text
    assert "سطر" in text and "ثانٍ" in text


def test_extract_links():
    html = '<a href="/a">A</a><a href="https://x.com">X</a>'
    assert extract_links(html) == ["/a", "https://x.com"]


def test_extract_links_none():
    assert extract_links("<p>no links</p>") == []
    assert extract_links("") == []


def test_extract_images():
    html = '<img src="a.png" alt="a"><img src=\'b.png\'>'
    assert extract_images(html) == ["a.png", "b.png"]


def test_remove_tag_with_content():
    html = "before<script>alert(1)</script>after"
    assert remove_tag(html, "script") == "beforeafter"


def test_remove_tag_missing_ok():
    assert remove_tag("text", "script") == "text"


def test_has_tag():
    assert has_tag("<P>x</P>", "p") is True
    assert has_tag("<div>x</div>", "p") is False


def test_arabic_content_preserved():
    html = "<p>النص العربي &amp; الرموز</p>"
    out = strip_tags(html)
    assert "النص العربي & الرموز" in out
