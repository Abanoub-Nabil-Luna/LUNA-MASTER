"""اختبارات luna_html_strip — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_html_strip import (
        extract_tag_names,
        has_dangerous_content,
        remove_script_and_style,
        strip_tags_raw,
        strip_to_text,
        tag_count,
)


def test_extract_tag_names():
        assert extract_tag_names("<p>a<b>c</b></p>") == ["p", "b", "b", "p"]


def test_remove_script():
        out = remove_script_and_style("a<script>x</script>b<style>y</style>c")
        assert out == "abc"


def test_strip_to_text():
        out = strip_to_text("<p>أول</p><p>ثانٍ</p>")
        assert out == "أول\nثانٍ"


def test_strip_entities():
        assert strip_to_text("a&nbsp;b&amp;c") == "a b&c"


def test_strip_tags_raw():
        assert strip_tags_raw("x<em>y</em>z") == "xyz"


def test_tag_count():
        assert tag_count("<b>1</b><b>2</b>", "b") == 2


def test_has_dangerous():
        assert has_dangerous_content("<script>x</script>") is True
        assert has_dangerous_content("<p>safe</p>") is False
        assert has_dangerous_content("a onclick=onerror='x'") is True
