"""اختبارات luna_escape_xml — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_escape_xml import (
        cdata_wrap,
        clean_illegal,
        escape_xml,
        is_well_formed_simple,
        tag,
        unescape_xml,
)


def test_escape_xml():
        assert escape_xml('<a b="c">') == "&lt;a b=&quot;c&quot;&gt;"


def test_unescape_roundtrip():
        original = "x < y & z > 'w'"
        assert unescape_xml(escape_xml(original)) == original


def test_clean_illegal():
        assert clean_illegal("a\x00b\x08c") == "abc"
        assert clean_illegal("ab\tc") == "ab\tc"


def test_cdata_wrap():
        out = cdata_wrap("data with ]]>' inside")
        assert out.startswith("<![CDATA[")
        assert out.endswith("]]>")


def test_tag():
        assert tag("name", "ali") == "<name>ali</name>"
        out = tag("item", "v", id="1")
        assert out == '<item id="1">v</item>'


def test_is_well_formed():
        assert is_well_formed_simple("<a><b></b></a>") is True
        assert is_well_formed_simple("<a><b></a>") is False
        assert is_well_formed_simple("<a>") is False


def test_escape_amp_only():
        assert escape_xml("&") == "&amp;"
