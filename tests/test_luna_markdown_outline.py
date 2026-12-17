"""اختبارات مستخرج المخطط: أسوار الكود، القفزات، والحتمية."""

import pytest

from modules.core.luna_markdown_outline import (
    OutlineError,
    extract_outline,
    flat_titles,
    render_outline,
)


DOC = "# التقرير الرئيسي\nنص تمهيدي\n## الخلفية\n\x60\x60\x60\n# ليست عناوين داخل السور\n## ولا هذه\n\x60\x60\x60\n### تفصيل بعد السور\n"

OUTLINE_DOC = "# عنوان\n## فرع\n#### قفزة عميقة\n## عاد\n# ختام\n"


def test_basic_extraction_with_line_numbers():
    outline = extract_outline("# أ\nنص\n## ب\n")
    assert [(entry.level, entry.title, entry.line_number) for entry in outline.entries] == [
        (1, "أ", 1), (2, "ب", 3),
    ]
    assert outline.valid


def test_code_fence_headings_ignored():
    outline = extract_outline(DOC)
    titles = [entry.title for entry in outline.entries]
    assert "ليست عناوين داخل السور" not in titles
    assert "ولا هذه" not in titles
    assert "التقرير الرئيسي" in titles
    assert [entry.title for entry in outline.entries] == [
        "التقرير الرئيسي", "الخلفية", "تفصيل بعد السور",
    ]
    assert outline.valid


def test_level_jump_reported_exactly():
    outline = extract_outline(OUTLINE_DOC)
    assert not outline.valid
    assert outline.issues == ("level_jump:3:2:4",)


def test_empty_heading_flagged():
    outline = extract_outline("##   \n# حقيقي")
    assert outline.issues == ("empty_heading:1",)
    assert [entry.title for entry in outline.entries] == ["حقيقي"]


def test_deep_levels_supported():
    outline = extract_outline("###### عمق سادس\n")
    assert outline.entries[0].level == 6


def test_validation_codes():
    with pytest.raises(OutlineError) as wrong_type:
        extract_outline(5)  # type: ignore[arg-type]
    assert wrong_type.value.code == "text_invalid"
    with pytest.raises(OutlineError) as wrong_outline:
        flat_titles("nope")  # type: ignore[arg-type]
    assert wrong_outline.value.code == "outline_invalid"


def test_flat_titles_order():
    assert flat_titles(extract_outline(OUTLINE_DOC)) == ("عنوان", "فرع", "قفزة عميقة", "عاد", "ختام")


def test_render_outline_deterministic_arabic():
    outline = extract_outline(OUTLINE_DOC)
    once = render_outline(outline)
    assert once == render_outline(outline)
    assert once.startswith("المخطط — عناوين: 5 | هيكليًا: ملاحظات: 1")
    assert "- عنوان (س1)" in once
    assert "    - قفزة عميقة (س3)" in once
    assert "! level_jump:3:2:4" in once
    clean = render_outline(extract_outline("# وحيد"))
    assert clean.startswith("المخطط — عناوين: 1 | هيكليًا: سليم")
    with pytest.raises(OutlineError):
        render_outline("nope")  # type: ignore[arg-type]
