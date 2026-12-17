# -*- coding: utf-8 -*-
"""اختبارات باني جدول المحتويات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_table_of_contents_builder.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_table_of_contents_builder", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _build(mod, lines):
    builder = mod.TableOfContentsBuilder()
    for line in lines:
        builder.feed(line)
    return builder


def test_levels_and_numbering(mod):
    builder = _build(mod, ["# مقدمة", "# الإعداد", "## المتطلبات", "### الشبكة", "## الحزمة", "# الخلاصة"])
    entries = builder.entries()
    assert [entry["number"] for entry in entries] == ["1", "2", "2.1", "2.1.1", "2.2", "3"]
    assert [entry["level"] for entry in entries] == [1, 1, 2, 3, 2, 1]


def test_number_resets_on_level_jump(mod):
    builder = _build(mod, ["# أ", "#### عمق مفاجئ", "# ب"])
    entries = builder.entries()
    assert entries[1]["number"] == "1.0.0.1"
    assert entries[2]["number"] == "2"


def test_code_fence_protection(mod):
    builder = _build(mod, ["# حقيقي", "```python", "# داخل كود", "```", "# ثاني"])
    assert len(builder.entries()) == 2
    assert builder.entries()[1]["title"] == "ثاني"


def test_non_heading_and_empty_title_skipped(mod):
    builder = _build(mod, ["نص عادي", "##", "#   ", "####### سبعة"])
    assert builder.entries() == []
    assert builder.skipped() >= 1


def test_non_string_line_counts_skipped(mod):
    builder = mod.TableOfContentsBuilder()
    builder.feed(42)
    builder.feed(None)
    builder.feed("# عنوان")
    assert builder.skipped() == 2
    assert len(builder.entries()) == 1


def test_anchor_slug_arabic_and_spaces(mod):
    assert mod.anchor_slug("فصل الأول: الأساس") == "فصل-الأول-الأساس"
    assert mod.anchor_slug("Mixed نص 123!") == "mixed-نص-123"
    with pytest.raises(mod.TOCError):
        mod.anchor_slug("   ")
    with pytest.raises(mod.TOCError):
        mod.anchor_slug("!!!")


def test_render_markdown_indented_links(mod):
    builder = _build(mod, ["# أ", "## ب"])
    rendered = builder.render_markdown()
    assert rendered.splitlines() == [
        "- 1 [أ](#أ)",
        "  - 1.1 [ب](#ب)",
    ]


def test_trailing_hashes_stripped(mod):
    builder = _build(mod, ["# عنوان متبوع ###"])
    assert builder.entries()[0]["title"] == "عنوان متبوع"


def test_toc_error_message(mod):
    with pytest.raises(mod.TOCError) as exc:
        mod.anchor_slug(None)
    assert "فارغ" in str(exc.value) or "صالحة" in str(exc.value)
