"""اختبارات محرك الفروق: LCS دقيق، كتل وسياق، وإحصاءات صادقة."""

import pytest

from modules.core.luna_text_diff import (
    DiffError,
    diff_lines,
    diff_stats,
    group_hunks,
    render_diff,
    split_lines,
)


# -- التقسيم ------------------------------------------------------------------

def test_split_lines_trailing_and_empty():
    assert split_lines("أ\nب") == ("أ", "ب")
    assert split_lines("أ\nب\n") == ("أ", "ب")     # سطر جديد ختامي لا يصنع سطرًا فارغًا
    assert split_lines("") == ()
    with pytest.raises(DiffError) as wrong_type:
        split_lines(5)  # type: ignore[arg-type]
    assert wrong_type.value.code == "text_invalid"


# -- الفروق -------------------------------------------------------------------

def test_identical_texts_all_equal():
    ops = diff_lines("أ\nب", "أ\nب")
    assert all(operation.op == "equal" for operation in ops)
    stats = diff_stats(ops)
    assert (stats.equal, stats.inserted, stats.deleted) == (2, 0, 0)


def test_insert_delete_and_replace_ops():
    ops = diff_lines("أ\nب\nج", "أ\nبَدل\nج\nزائد")
    kinds = [(operation.op, operation.line) for operation in ops]
    assert ("delete", "ب") in kinds
    assert ("insert", "بَدل") in kinds
    assert ("insert", "زائد") in kinds
    stats = diff_stats(ops)
    assert stats.inserted == 2 and stats.deleted == 1 and stats.equal == 2


def test_pure_addition_and_pure_deletion():
    assert [operation.op for operation in diff_lines("", "أ\nب")] == ["insert", "insert"]
    assert [operation.op for operation in diff_lines("أ\nب", "")] == ["delete", "delete"]


def test_diff_indices_are_exact():
    ops = diff_lines("س1\nس2\nس3", "س1\nس3")
    deleted = [operation for operation in ops if operation.op == "delete"]
    assert len(deleted) == 1
    assert deleted[0].old_index == 1 and deleted[0].new_index is None
    equal_ops = [operation for operation in ops if operation.op == "equal"]
    assert equal_ops[-1].old_index == 2 and equal_ops[-1].new_index == 1


def test_diff_stats_validates_input():
    with pytest.raises(DiffError) as wrong_type:
        diff_stats(["ops"])  # type: ignore[arg-type]
    assert wrong_type.value.code == "op_invalid"


# -- الكتل والسياق ------------------------------------------------------------

def test_group_hunks_merges_nearby_changes():
    old = "س1\nس2\nس3\nس4\nس5\nس6\nس7"
    new = "س1\nX\nس3\nس4\nس5\nس6\nY"
    ops = diff_lines(old, new)
    close = group_hunks(ops, context=3)
    far = group_hunks(ops, context=0)
    assert len(close) == 1      # التغييران ضمن السياق 3 يندمجان
    assert len(far) == 2        # بلا سياق يبقيان كتلتين
    with pytest.raises(DiffError) as bad_context:
        group_hunks(ops, context=9)
    assert bad_context.value.code == "context_invalid"


def test_no_changes_no_hunks():
    assert group_hunks(diff_lines("نفس", "نفس"), context=2) == ()


# -- العرض الحتمي -------------------------------------------------------------

def test_render_diff_deterministic_arabic():
    old = "أ\nب\nج"
    new = "أ\nب2\nج\nد"
    once = render_diff(old, new, context=1)
    assert once == render_diff(old, new, context=1)
    assert once.startswith("الفرق — محفوظ: 2 | مضاف: 2 | محذوف: 1 | كتل: 1")
    assert "@@ كتلة 1 @@" in once
    assert "- ب" in once and "+ ب2" in once and "+ د" in once
    assert "  أ" in once        # سياق محفوظ بعلامة مسافة
    with pytest.raises(DiffError):
        render_diff(5, "نص")  # type: ignore[arg-type]
