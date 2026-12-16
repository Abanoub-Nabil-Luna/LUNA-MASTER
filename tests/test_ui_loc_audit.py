"""Regression tests for the reproducible UI source-line inventory."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from audit_ui_loc import build_report, count_source  # noqa: E402


def test_counts_physical_nonblank_blank_and_comment_lines(tmp_path):
    source = tmp_path / "main.py"
    source.write_text(
        '# module comment\n\nvalue = 1  # inline comment\nprint(value)\n',
        encoding="utf-8",
    )
    result = count_source(source, tmp_path)
    assert result == {
        "file": "main.py",
        "physical_lines": 4,
        "nonblank_lines": 3,
        "blank_lines": 1,
        "comment_token_lines": 2,
    }


def test_scope_includes_only_first_party_ui_roots(tmp_path):
    (tmp_path / "main.py").write_text('app = True\n', encoding="utf-8")
    (tmp_path / "lok_ui_kit.py").write_text('kit = True\n', encoding="utf-8")
    (tmp_path / "modules" / "ui").mkdir(parents=True)
    (tmp_path / "modules" / "ui" / "page.py").write_text('page = True\n', encoding="utf-8")
    (tmp_path / "luna_design").mkdir()
    (tmp_path / "luna_design" / "theme.py").write_text('theme = True\n', encoding="utf-8")
    (tmp_path / "modules" / "core").mkdir(parents=True)
    (tmp_path / "modules" / "core" / "engine.py").write_text('engine = True\n', encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_ui.py").write_text('test = True\n', encoding="utf-8")
    (tmp_path / "third_party").mkdir()
    (tmp_path / "third_party" / "vendor.py").write_text('vendor = True\n', encoding="utf-8")

    report = build_report(tmp_path)
    assert report["counted_files"] == 4
    assert report["totals"]["physical_lines"] == 4
    assert {row["file"] for row in report["files"]} == {
        "main.py", "lok_ui_kit.py", "modules/ui/page.py", "luna_design/theme.py"
    }
    assert report["parse_errors"] == []


def test_invalid_python_is_reported_instead_of_silently_counted(tmp_path):
    (tmp_path / "main.py").write_text('def broken(:\n', encoding="utf-8")
    report = build_report(tmp_path)
    assert report["counted_files"] == 0
    assert len(report["parse_errors"]) == 1
    assert report["parse_errors"][0]["file"] == "main.py"
