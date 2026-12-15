from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "main.py"
GROUP = ROOT / "modules" / "core" / "features" / "loky_group13.py"


def _function(tree: ast.AST, name: str):
    return next(
        node for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == name
    )


def _calls(node: ast.AST) -> list[str]:
    found = []
    for child in ast.walk(node):
        if not isinstance(child, ast.Call):
            continue
        if isinstance(child.func, ast.Name):
            found.append(child.func.id)
        elif isinstance(child.func, ast.Attribute):
            found.append(child.func.attr)
    return found


def test_all_archive_entry_points_return_the_group_thirteen_index_instance():
    source = MAIN.read_text(encoding="utf-8")
    tree = ast.parse(source)
    accessor = _function(tree, "_get_archive_index")
    calls = _calls(accessor)
    attributes = [
        node.attr for node in ast.walk(accessor)
        if isinstance(node, ast.Attribute)
    ]

    assert "GROUP_THIRTEEN" in {
        node.id for node in ast.walk(accessor) if isinstance(node, ast.Name)
    }
    assert "archive_index" in attributes
    assert "ArchiveIndex" not in calls
    assert "_ARCHIVE_INDEX" not in source
    assert "lok_data' / 'archive' / 'archive.sqlite3" not in source


def test_group_thirteen_and_files_workspace_open_the_same_archive_center():
    source = MAIN.read_text(encoding="utf-8")
    tree = ast.parse(source)
    group_center = _function(tree, "open_group_thirteen_center")
    open_center = _function(tree, "open_archive_center")
    archive_selected = _function(tree, "archive_selected_file")

    assert "open_archive_center" in _calls(group_center)
    assert "show_archive_center" in _calls(open_center)
    assert "_get_archive_index" in _calls(open_center)
    assert "_get_archive_index" in _calls(archive_selected)


def test_group_thirteen_has_one_canonical_database_and_legacy_merge():
    source = GROUP.read_text(encoding="utf-8")
    assert "self.archive_database_path = self.data_dir / 'archive_index.sqlite3'" in source
    assert "self._archive = ArchiveIndex(self.archive_database_path)" in source
    assert "legacy_archive_path = self.root / 'lok_data' / 'archive' / 'archive.sqlite3'" in source
    assert "self._archive.merge_from_database(legacy_archive_path)" in source
    assert "self.archive_index" in source

def test_archive_center_exposes_filename_and_tag_filters():
    archive_ui = (ROOT / "modules" / "ui" / "archive_center.py").read_text(encoding="utf-8")
    assert 'self.tag_filter = QLineEdit(self)' in archive_ui
    assert 'self.tag_filter.textChanged.connect(self.refresh)' in archive_ui
    assert 'self.tag_filter.text().strip() or None' in archive_ui
    assert 'self.controller.list_items(' in archive_ui
