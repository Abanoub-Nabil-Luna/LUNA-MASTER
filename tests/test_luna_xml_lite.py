"""اختبارات luna_xml_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_xml_lite import (
    XmlError,
    attr,
    deep_text,
    find_all,
    find_first,
    parse_xml,
    text_of,
    to_xml,
)

DOC = """<?xml version="1.0"?>
<!-- تعليق -->
<catalog>
  <book id="1" lang="ar">
    <title>العنوان الأول</title>
    <price currency="EGP">150</price>
  </book>
  <book id="2">
    <title>Second</title>
  </book>
</catalog>"""


def test_parse_root_and_children():
    root = parse_xml(DOC)
    books = find_all(root, "book")
    assert len(books) == 2


def test_attributes():
    root = parse_xml(DOC)
    first = find_all(root, "book")[0]
    assert attr(first, "id") == "1"
    assert attr(first, "lang") == "ar"
    assert attr(first, "missing", "dflt") == "dflt"


def test_nested_text():
    root = parse_xml(DOC)
    first = find_all(root, "book")[0]
    title = find_first(first, "title")
    assert text_of(title) == "العنوان الأول"


def test_self_closing_tag():
    root = parse_xml('<a><b/><c>text</c></a>')
    assert len(root["children"]) == 1
    node_a = root["children"][0]
    assert len(node_a["children"]) == 2


def test_cdata_preserved():
    root = parse_xml("<data><![CDATA[if (a < b) && c]]></data>")
    assert text_of(root["children"][0]) == "if (a < b) && c"


def test_comments_and_pi_ignored():
    root = parse_xml("<!-- c1 --><x>t<?pi data?></x>")
    assert text_of(root["children"][0]) == "t"


def test_mismatched_tag_raises():
    try:
        parse_xml("<a><b></a></b>")
        assert False, "expected XmlError"
    except XmlError:
        pass


def test_unclosed_tag_raises():
    try:
        parse_xml("<a><b>")
        assert False, "expected XmlError"
    except XmlError:
        pass


def test_unclosed_comment_raises():
    try:
        parse_xml("<!-- nope")
        assert False, "expected XmlError"
    except XmlError:
        pass


def test_unexpected_closing_raises():
    try:
        parse_xml("</a>")
        assert False, "expected XmlError"
    except XmlError:
        pass


def test_find_first_missing():
    root = parse_xml("<a></a>")
    assert find_first(root, "zzz") is None


def test_deep_text():
    root = parse_xml("<a>one<b>two</b>three</a>")
    assert "one" in deep_text(root)
    assert "two" in deep_text(root)
    assert "three" in deep_text(root)


def test_to_xml_round_trip():
    root = parse_xml(DOC)
    rendered = to_xml(root)
    again = parse_xml(rendered)
    assert len(find_all(again, "book")) == 2
    titles = [text_of(t) for t in find_all(again, "title")]
    assert titles == ["العنوان الأول", "Second"]
