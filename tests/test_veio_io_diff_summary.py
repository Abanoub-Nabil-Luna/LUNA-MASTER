# -*- coding: utf-8 -*-
"""اختبارات ملخص فروق الملفات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_io_diff_summary.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_io_diff_summary", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_diff(*file_blocks):
    return "\n".join(file_blocks)


def file_block(path, added=0, removed=0, new=False, deleted=False):
    lines = [f"diff --git a/{path} b/{path}"]
    lines.append("index 111..222 100644")
    if new:
        lines.append("new file mode 100644")
    if deleted:
        lines.append("deleted file mode 100644")
    lines.append("--- a/" + path if not new else "--- /dev/null")
    lines.append("+++ b/" + path if not deleted else "+++ /dev/null")
    lines.append("@@ -1,3 +1,3 @@")
    lines.extend(" سياق")
    lines.extend("+" + f"مضاف{i}" for i in range(added))
    lines.extend("-" + f"محذوف{i}" for i in range(removed))
    return "\n".join(lines)


def test_rejects_non_diff_text(mod):
    for bad in ("", "نص عادي", "--- a/x\n+++ b/x"):
        with pytest.raises(mod.DiffSummaryError):
            mod.summarize_diff(bad)


def test_single_file_counts(mod):
    report = mod.summarize_diff(file_block("modules/core/x.py", added=3, removed=2))
    assert report["file_count"] == 1
    entry = report["files"][0]
    assert entry["added"] == 3 and entry["removed"] == 2 and entry["churn"] == 5
    assert entry["is_new"] is False and entry["is_deleted"] is False


def test_new_and_deleted_flags(mod):
    diff = make_diff(
        file_block("new_file.py", added=5, new=True),
        file_block("old_file.py", removed=4, deleted=True),
    )
    report = mod.summarize_diff(diff)
    assert report["new_files"] == ["new_file.py"]
    assert report["deleted_files"] == ["old_file.py"]


def test_header_minus_plus_lines_not_counted(mod):
    diff = file_block("x.py", added=1, removed=1)
    report = mod.summarize_diff(diff)
    entry = report["files"][0]
    assert entry["added"] == 1 and entry["removed"] == 1


def test_order_new_first_then_churn_then_name(mod):
    diff = make_diff(
        file_block("z_old.py", added=1),
        file_block("a_old.py", added=10),
        file_block("m_new.py", added=1, new=True),
    )
    report = mod.summarize_diff(diff)
    order = [entry["path"] for entry in report["files"]]
    assert order == ["m_new.py", "a_old.py", "z_old.py"]


def test_totals_and_noisy(mod):
    diff = make_diff(
        file_block("big.py", added=80, removed=40),
        file_block("small.py", added=2),
    )
    report = mod.summarize_diff(diff)
    assert report["total_added"] == 82 and report["total_removed"] == 40
    assert report["noisy_files"] == ["big.py"]


def test_multiple_files_counts_isolated(mod):
    diff = make_diff(
        file_block("one.py", added=2, removed=1),
        file_block("two.py", added=5, removed=0),
    )
    report = mod.summarize_diff(diff)
    by_path = {entry["path"]: entry for entry in report["files"]}
    assert by_path["one.py"]["added"] == 2 and by_path["one.py"]["removed"] == 1
    assert by_path["two.py"]["added"] == 5 and by_path["two.py"]["removed"] == 0
