# -*- coding: utf-8 -*-
"""عقود مصدرية لصفحة المشاريع والمخرجات في main.py — بدون تشغيل PySide6.

البيئة هنا بلا شاشة/PySide6: الاختبارات تثبت أن الصفحة موجودة موصولة فعليًا
بالمخزن الحقيقي (ProjectWorkspaceStore/ArtifactWorkspaceStore) وأن الربط
يستخدم الذاكرة العامة (فهرس المحادثات) لا عزلًا، وأن المعاينة آمنة بلا تنفيذ.
"""
from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _main() -> str:
    pytest.importorskip("main_source")
    from main_source import main_source
    return main_source()


def test_projects_page_exists_and_is_wired_to_real_store():
    main = _main()
    assert "projects_page, projects_page_layout = _make_workspace_page(" in main
    assert "pages.addWidget(projects_page)" in main
    assert "projects_nav_button" in main
    assert "PROJECT_WORKSPACES.list_projects(include_archived=True)" in main
    assert "PROJECT_WORKSPACES.create_project(" in main
    assert "PROJECT_WORKSPACES.update_project(" in main
    assert "PROJECT_WORKSPACES.delete_project(" in main
    assert "PROJECT_WORKSPACES.add_conversation(" in main
    assert "PROJECT_WORKSPACES.add_link(" in main


def test_project_page_links_shared_conversation_graph_not_memory_isolation():
    main = _main()
    assert "CONVERSATION_GRAPH.register_conversation(" in main
    assert "CONVERSATION_GRAPH.link(" in main
    assert "'same_project'" in main
    assert "memory_namespace" not in main


def test_artifacts_preview_is_inert_and_versions_are_restorable():
    main = _main()
    assert "ARTIFACTS.get_artifact(" in main
    assert "ARTIFACTS.list_artifacts(" in main
    assert "ARTIFACTS.create_artifact(" in main
    assert "ARTIFACTS.restore_version(" in main
    assert "setPlainText(content)" in main
    assert "view.setHtml(" not in main
    assert "لا يُنفَّذ" in main


def test_artifacts_support_in_place_editing_with_stale_version_guard():
    main = _main()
    assert "artifact_edit_button.clicked.connect(edit_artifact_from_page)" in main
    assert "ARTIFACTS.update_artifact(" in main
    assert "expected_version=current_version" in main
    assert "تعارض إصدارات" in main


def test_projects_page_handles_unavailable_store_without_crash_contract():
    main = _main()
    assert "if PROJECT_WORKSPACES is None:" in main
    assert "if ARTIFACTS is None:" in main
