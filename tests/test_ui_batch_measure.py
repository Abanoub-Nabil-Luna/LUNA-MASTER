"""Tests for production-only UI batch line counting."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from measure_ui_batch import (  # noqa: E402
    BatchMeasureError,
    _non_python_code_lines,
    count_added_code_lines,
    is_ui_production_path,
    parse_added_lines,
    python_code_lines,
)


def test_parse_added_lines_tracks_new_file_line_numbers_across_hunks():
    diff = """diff --git a/main.py b/main.py
--- a/main.py
+++ b/main.py
@@ -1,0 +2,2 @@
+first = 1
+# comment
@@ -8 +10 @@
-old = 1
+new = 2
"""
    assert parse_added_lines(diff) == {"main.py": {2, 3, 10}}


def test_python_code_line_counter_excludes_comments_blank_lines_and_docstrings():
    source = '''"""module docs
continued docs
"""

# comment
value = 1  # inline comment

def run():
    """function docs"""
    # body comment
    return value
'''
    assert python_code_lines(source) == {6, 8, 11}


def test_python_code_counter_rejects_syntax_errors():
    with pytest.raises(BatchMeasureError):
        python_code_lines("def broken(:\n", "broken.py")


def test_stylesheet_counter_excludes_multiline_and_line_comments():
    source = """/* theme docs
   more docs
*/
QPushButton {
    color: white;
    /* inline note */
    border-radius: 8px;
}
// js-style comment
#composer {
    opacity: 1;
}
"""
    assert _non_python_code_lines(source, ".qss") == {4, 5, 7, 8, 10, 11, 12}


def test_html_counter_excludes_multiline_comments():
    source = """<!--
private implementation note
-->
<button>Send</button>
"""
    assert _non_python_code_lines(source, ".html") == {4}


def test_only_first_party_ui_runtime_files_are_counted():
    assert is_ui_production_path("main.py")
    assert is_ui_production_path("modules/ui/accessibility.py")
    assert is_ui_production_path("luna_design/glass.py")
    assert not is_ui_production_path("tests/test_ui.py")
    assert not is_ui_production_path("docs/ui.md")
    assert not is_ui_production_path("modules/core/engine.py")
    assert not is_ui_production_path("modules/ui/generated/cache.py")


def test_count_added_code_lines_intersects_diff_additions_with_real_python_code():
    source = """# docs
value = 1

# comment
value += 1
"""
    assert count_added_code_lines("modules/ui/example.py", source, {1, 2, 4, 5}) == 2



def test_quality_gates_enforces_ten_thousand_production_lines_per_pull_request():
    workflow = (ROOT / ".github" / "workflows" / "quality-gates.yml").read_text(encoding="utf-8")
    assert "python scripts/measure_ui_batch.py" in workflow
    assert "--minimum 10000" in workflow
    assert "github.event_name == 'pull_request'" in workflow
