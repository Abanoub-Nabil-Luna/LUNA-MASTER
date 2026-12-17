"""اختبارات luna_markdown_toc — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_markdown_toc import (
    build_toc,
    heading_stats,
    headings,
    insert_toc,
    outline_text,
    renumber_sections,
    slugify,
)

FENCE = chr(96) * 3

DOC = """# الدليل
مقدمة نصية.

## التثبيت
خطوات.

### المتطلبات
- بايثون

## الاستخدام
أمثلة.
"""


def test_headings_basic():
    got = headings(DOC)
    assert got[0] == (1, "الدليل")
    assert got[1] == (2, "التثبيت")
    assert (3, "المتطلبات") in got
    assert len(got) == 5


def test_headings_skips_code_blocks():
    text = FENCE + "python\n# not heading\n" + FENCE + "\n# real heading"
    got = headings(text)
    assert got == [(1, "real heading")]


def test_headings_empty():
    assert headings("") == []


def test_slugify_arabic():
    assert slugify("دليل الاستخدام!") == "دليل-الاستخدام"


def test_slugify_english():
    assert slugify("Getting Started (v2)") == "getting-started-v2"


def test_slugify_empty():
    assert slugify("") == "section"


def test_build_toc_levels():
    toc = build_toc(DOC, max_level=2)
    assert "### " not in toc
    assert "- [الدليل](#الدليل)" in toc
    assert "المتطلبات" not in toc


def test_build_toc_indent():
    toc = build_toc(DOC, max_level=6, indent="    ")
    assert toc.split("\n")[2].startswith("    - ")


def test_build_toc_bad_level():
    try:
        build_toc(DOC, max_level=9)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_insert_toc():
    doc = "<!-- TOC -->\n\n## أ\n\n## ب"
    out = insert_toc(doc)
    assert "- [أ](#أ)" in out
    assert "<!-- TOC -->" not in out


def test_insert_toc_no_marker():
    assert insert_toc("بلا علامة") == "بلا علامة"


def test_renumber_sections():
    out = renumber_sections(DOC)
    assert "# 1 الدليل" in out
    assert "## 1.1 التثبيت" in out
    assert "### 1.1.1 المتطلبات" in out
    assert "## 1.2 الاستخدام" in out


def test_renumber_skips_code():
    text = FENCE + "\n# كود\n" + FENCE + "\n# عنوان"
    out = renumber_sections(text)
    assert "# كود" in out.split(FENCE)[1] or "# كود" in out
    assert "# 1 عنوان" in out


def test_heading_stats():
    stats = heading_stats(DOC)
    assert stats == {1: 1, 2: 2, 3: 1}


def test_outline_text():
    outline = outline_text(DOC)
    assert outline.startswith("• الدليل")
    assert "  • التثبيت" in outline
