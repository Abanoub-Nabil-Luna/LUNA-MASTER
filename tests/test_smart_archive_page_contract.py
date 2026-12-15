from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UI_PATH = ROOT / "modules" / "ui" / "smart_archive_page.py"
MAIN_PATH = ROOT / "main.py"


def _calls(node: ast.AST) -> list[str]:
    result = []
    for child in ast.walk(node):
        if not isinstance(child, ast.Call):
            continue
        if isinstance(child.func, ast.Name):
            result.append(child.func.id)
        elif isinstance(child.func, ast.Attribute):
            result.append(child.func.attr)
    return result


def test_main_group_thirteen_center_uses_the_interactive_archive_panel():
    tree = ast.parse(MAIN_PATH.read_text(encoding="utf-8"))
    function = next(
        node for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == "open_group_thirteen_center"
    )
    calls = _calls(function)
    assert "build_smart_archive_panel" in calls
    assert "build_smart_archive_panel" in MAIN_PATH.read_text(encoding="utf-8")


def test_archive_panel_uses_user_selected_files_and_exposes_management_actions():
    source = UI_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source)
    function = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "build_smart_archive_panel"
    )
    calls = set(_calls(function))

    assert "getOpenFileName" in calls
    assert "archive_file" in calls
    assert "list_archived" in calls
    assert "update_archive_tags" in calls
    assert "remove_archive_record" in calls
    assert "set_archive_retention" in calls
    assert "preview_expired_archive" in calls
    assert "purge_expired_archive" in calls
    assert "question" in calls



def test_archive_panel_exposes_explicit_content_indexing_opt_in():
    source = UI_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source)
    function = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "build_smart_archive_panel"
    )
    calls = set(_calls(function))
    assert "QCheckBox" in source
    assert "index_archive_content" in calls
    assert "document_reader" in source
    assert "DPAPI" in source
    assert "مشفّر" in source
    assert "archive_content_indexing_available" in source
    assert "archive_legacy_backup_retained" in source
    assert "archiveLegacyBackupNotice" in source
    assert "archiveMigrationErrorNotice" in source

def test_archive_panel_exposes_protected_content_preview_action():
    source = UI_PATH.read_text(encoding="utf-8")
    assert "service.get_archive_content(path)" in source
    assert "view_content_button" in source
    assert "record.get(\"content_indexed\")" in source
    assert "مشفّر" in source or "DPAPI" in source


def test_archive_panel_preserves_symlink_validation_and_metadata_only_cleanup():
    source = UI_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source)
    purge = next(
        node for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "purge_expired"
    )
    names = _calls(purge)
    assert names.index("question") < names.index("purge_expired_archive")
    assert 'purge_expired_archive(dry_run=False)' in source
    assert 'Path(path).expanduser())' in source
    assert 'Path(path).expanduser().resolve())' not in source
    assert "لن تُحذف الملفات الأصلية" in source
