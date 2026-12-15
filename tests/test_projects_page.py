from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, get_type_hints

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))
sys.path.insert(0, str(ROOT / "modules" / "core" / "features"))
sys.path.insert(0, str(ROOT / "modules" / "ui"))

from veio_project_workspace import ProjectWorkspaceStore  # noqa: E402
from projects_page import (  # noqa: E402
    ProjectsPageController,
    ProjectsPageError,
)


def make_store(tmp_path):
    return ProjectWorkspaceStore(tmp_path / "projects")


def make_controller(tmp_path):
    return ProjectsPageController(make_store(tmp_path))


def test_controller_requires_store():
    with pytest.raises(ProjectsPageError):
        ProjectsPageController(None)


def test_create_open_rename_and_list(tmp_path):
    controller = make_controller(tmp_path)
    created = controller.create("مشروع التخرج", description="متابعة المشروع")
    assert created["status"] == "active"
    detail = controller.open(created["id"])
    assert detail["name"] == "مشروع التخرج"
    assert detail["last_opened_at"]
    renamed = controller.rename(created["id"], "مشروع التخرج 2027")
    assert renamed["name"] == "مشروع التخرج 2027"
    rows = controller.list()
    assert [r["id"] for r in rows] == [created["id"]]
    text = ProjectsPageController.format_list(rows)
    assert "مشروع التخرج 2027" in text and "نشط" in text


def test_link_conversation_and_detail_formatting(tmp_path):
    controller = make_controller(tmp_path)
    created = controller.create("ممشروع", instructions="ركّز على الجودة")
    controller.link_conversation(created["id"], "conv-123")
    detail = controller.open(created["id"])
    assert "conv-123" in detail["conversation_ids"]
    text = ProjectsPageController.format_detail(detail)
    assert "المحادثات المرتبطة: 1" in text
    assert "ركّز على الجودة" in text


def test_archive_hides_from_default_list_and_reopen_restores(tmp_path):
    controller = make_controller(tmp_path)
    created = controller.create("قديم")
    controller.archive(created["id"])
    assert controller.list() == []
    archived = controller.list(include_archived=True)
    assert archived[0]["status"] == "archived"
    text = ProjectsPageController.format_list(archived)
    assert "مؤرشف" in text
    controller.reopen(created["id"])
    assert len(controller.list()) == 1


def test_delete_requires_explicit_confirm(tmp_path):
    controller = make_controller(tmp_path)
    created = controller.create("محذوف")
    assert controller.delete(created["id"], confirm=False) is False
    assert len(controller.list(include_archived=True)) == 1
    assert controller.delete(created["id"], confirm=True) is True
    assert controller.list(include_archived=True) == []


def test_memory_namespace_is_metadata_only_not_isolation(tmp_path):
    controller = make_controller(tmp_path)
    created = controller.create("مشروع أ")
    detail = controller.open(created["id"])
    assert "memory_namespace" in detail  # metadata للعرض فقط
    controller.link_conversation(created["id"], "conv-1")
    second = controller.create("مشروع ب")
    # الاسترجاع يبقى عبر الذاكرة العامة: لا يوجد أي استدعاء عزل هنا
    assert not hasattr(controller, "memory")
    assert second["id"] != created["id"]


def test_controller_store_annotation_resolves_at_runtime():
    assert get_type_hints(ProjectsPageController.__init__)["store"] is Any
