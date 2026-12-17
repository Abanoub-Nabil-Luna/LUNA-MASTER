"""اختبارات luna_front_matter — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_front_matter import (
    build_metadata,
    get_field,
    has_front_matter,
    parse_metadata,
    parse_scalar,
    split_document,
    strip_front_matter,
    update_field,
)

DOC = """---
title: دليل الاستخدام
tags:
  - python
  - tools
published: true
rating: 4.5
---

# المحتوى
نص المستند هنا.
"""


def test_split_document():
    header, body, found = split_document(DOC)
    assert found is True
    assert "title" in header
    assert body.startswith("# المحتوى")


def test_split_no_front_matter():
    header, body, found = split_document("نص عادي فقط")
    assert found is False
    assert header == ""
    assert body == "نص عادي فقط"


def test_parse_metadata_basic():
    meta = parse_metadata(DOC)
    assert meta["title"] == "دليل الاستخدام"
    assert meta["published"] is True
    assert meta["rating"] == 4.5


def test_parse_metadata_list():
    meta = parse_metadata(DOC)
    assert meta["tags"] == ["python", "tools"]


def test_get_field():
    assert get_field(DOC, "title") == "دليل الاستخدام"
    assert get_field(DOC, "missing", default="x") == "x"


def test_has_front_matter():
    assert has_front_matter(DOC) is True
    assert has_front_matter("بدون ترويسة") is False


def test_strip_front_matter():
    body = strip_front_matter(DOC)
    assert "title" not in body
    assert "# المحتوى" in body


def test_parse_scalar_types():
    assert parse_scalar("42") == 42
    assert parse_scalar("3.14") == 3.14
    assert parse_scalar("true") is True
    assert parse_scalar("false") is False
    assert parse_scalar("null") is None
    assert parse_scalar('"quoted"') == "quoted"
    assert parse_scalar("[1, 2, 3]") == [1, 2, 3]
    assert parse_scalar("{a: 1, b: x}") == {"a": 1, "b": "x"}


def test_parse_scalar_plain_string():
    assert parse_scalar("hello world") == "hello world"


def test_build_metadata_roundtrip():
    meta = {"title": "تقرير", "n": 5, "ok": True, "tags": ["أ", "ب"]}
    built = build_metadata(meta)
    assert parse_metadata(built) == meta


def test_build_metadata_quoting():
    built = build_metadata({"t": "has: colon"})
    assert '"has: colon"' in built


def test_update_field_existing():
    updated = update_field(DOC, "rating", 5)
    assert get_field(updated, "rating") == 5
    assert "# المحتوى" in updated


def test_update_field_new():
    updated = update_field("نص فقط", "author", "لونا")
    assert get_field(updated, "author") == "لونا"


def test_empty_front_matter():
    doc = "---\n---\nbody"
    assert parse_metadata(doc) == {}
