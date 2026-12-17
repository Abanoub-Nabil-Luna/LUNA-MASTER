# -*- coding: utf-8 -*-
"""اختبارات معاينة فروق النصوص — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_text_diff_preview.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_text_diff_preview", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_identical_all_equal(mod):
    differ = mod.TextDiffPreview()
    hunks = differ.compute("سطر1\nسطر2", "سطر1\nسطر2")
    assert all(hunk["op"] == "equal" for hunk in hunks)
    assert len(hunks) == 2


def test_insertion_detected(mod):
    differ = mod.TextDiffPreview()
    hunks = differ.compute("أ\nج", "أ\nب\nج")
    ops = [hunk["op"] for hunk in hunks]
    assert ops == ["equal", "insert", "equal"]
    assert hunks[1]["text"] == "ب"


def test_deletion_detected(mod):
    differ = mod.TextDiffPreview()
    hunks = differ.compute("أ\nب\nج", "أ\nج")
    ops = [hunk["op"] for hunk in hunks]
    assert ops == ["equal", "delete", "equal"]


def test_trailing_whitespace_ignored(mod):
    differ = mod.TextDiffPreview()
    hunks = differ.compute("سطر  ", "سطر")
    assert all(hunk["op"] == "equal" for hunk in hunks)


def test_preview_markers(mod):
    differ = mod.TextDiffPreview()
    preview = differ.preview("أ\nب", "أ\nب2")
    markers = [(item["marker"], item["text"]) for item in preview]
    assert markers == [(" ", "أ"), ("-", "ب"), ("+", "ب2")]


def test_preview_no_change_empty(mod):
    differ = mod.TextDiffPreview()
    assert differ.preview("نفس\nالنص", "نفس\nالنص") == []


def test_context_limits_window(mod):
    differ = mod.TextDiffPreview()
    old = "\n".join(f"L{i}" for i in range(10))
    new = "\n".join(f"L{i}" for i in range(10)) + "\nL10"
    preview = differ.preview(old, new, context=1)
    # أول 8 أسطر متساوية بعيدة عن التغيير الوحيد ⇒ خارج النافذة
    assert len(preview) == 3
    assert preview[0]["text"] == "L8"


def test_context_validation(mod):
    differ = mod.TextDiffPreview()
    for bad in (-1, 6, True, "ثلاثة"):
        with pytest.raises(mod.DiffError):
            differ.preview("أ", "أ", context=bad)


def test_summary_counts(mod):
    differ = mod.TextDiffPreview()
    summary = differ.summary("أ\nب\nج\nد", "أ\nX\nج")
    assert summary == {"added": 1, "removed": 2, "kept": 2, "changed": True}
    assert differ.summary("نص", "نص")["changed"] is False


def test_non_string_rejected(mod):
    differ = mod.TextDiffPreview()
    with pytest.raises(mod.DiffError):
        differ.compute(42, "نص")
    with pytest.raises(mod.DiffError):
        differ.compute("نص", None)


def test_line_limit(mod):
    differ = mod.TextDiffPreview()
    with pytest.raises(mod.DiffError):
        differ.compute("\n".join("س" for _ in range(mod.MAX_LINES + 1)), "")


def test_line_numbers_tracked(mod):
    differ = mod.TextDiffPreview()
    hunks = differ.compute("أ\nب\nج", "أ\nج")
    deleted = next(h for h in hunks if h["op"] == "delete")
    assert deleted["old_no"] == 2
    assert deleted["new_no"] is None
