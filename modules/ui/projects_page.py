# -*- coding: utf-8 -*-
"""صفحة Projects — وحدة تحكم بلا Qt + لوحة واجهة (المرحلتان 8 و15).

المخزن veio_project_workspace.ProjectWorkspaceStore هو المالك الوحيد للبيانات
(بلا تخزين مكرر): هذه الوحدة تحكم وعرض فقط.
* ربط محادثة بمشروع عبر add_conversation كما هو.
* instructions وسياق المشروع يُقرآن من المخزن — الذاكرة القابلة للاسترجاع تبقى
  عامة ومشتركة: حقل memory_namespace في بيانات المشروع metadata للعرض فقط
  ولا يُستخدم لعزل الاسترجاع (قرار المالك: ذاكرة عامة واحدة).
* حذف مشروع لا يتم إلا بـconfirm صريحة — سياسة المخزن نفسها بلا تجاوز.
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QListWidget, QVBoxLayout
from typing import Any

STATE_LABELS = {"active": "نشط", "paused": "متوقف", "archived": "مؤرشف"}


class ProjectsPageError(ValueError):
    """خطأ عقد صفحة المشاريع."""


class ProjectsPageController:
    """تحكم رقيق فوق ProjectWorkspaceStore — بلا منطق تخزين مكرر."""

    def __init__(self, store: Any) -> None:
        if store is None or not callable(getattr(store, "create_project", None)):
            raise ProjectsPageError("ProjectWorkspaceStore مطلوب — لا مخزن ثانٍ.")
        self.store = store

    def create(self, name: str, description: str = "", instructions: str = "") -> dict:
        return dict(self.store.create_project(name, description=description,
                                              instructions=instructions))

    def rename(self, project_id: str, name: str) -> dict:
        return dict(self.store.update_project(project_id, name=name))

    def set_status(self, project_id: str, status: str) -> dict:
        return dict(self.store.update_project(project_id, status=status))

    def archive(self, project_id: str) -> dict:
        return self.set_status(project_id, "archived")

    def reopen(self, project_id: str) -> dict:
        return self.set_status(project_id, "active")

    def link_conversation(self, project_id: str, conversation_id: str) -> dict:
        return dict(self.store.add_conversation(project_id, str(conversation_id or "")))

    def open(self, project_id: str) -> dict:
        """فتح مشروع: يحدّث آخر فتح ويعيد التفاصيل الكاملة."""
        return dict(self.store.get_project(project_id, mark_opened=True))

    def list(self, include_archived: bool = False) -> list:
        return list(self.store.list_projects(include_archived=include_archived))

    def delete(self, project_id: str, *, confirm: bool = False) -> bool:
        return bool(self.store.delete_project(project_id, confirm=confirm))

    @staticmethod
    def format_list(rows: list, include_archived: bool = False) -> str:
        if not rows:
            return "لا مشاريع بعد — أنشئ مشروعك الأول."
        lines = []
        for row in rows:
            state = STATE_LABELS.get(str(row.get("status", "")), str(row.get("status", "")))
            opened = str(row.get("last_opened_at") or "")[:16] or "لم يُفتح"
            lines.append("• " + str(row.get("name", "?")) + " (" + state + ") — محادثات: "
                         + str(len(row.get("conversation_ids") or [])) + " — آخر فتح: " + opened)
        return "\n".join(lines)

    @staticmethod
    def format_detail(detail: dict) -> str:
        if not detail:
            return "لا يوجد مشروع محدد."
        state = STATE_LABELS.get(str(detail.get("status", "")), str(detail.get("status", "")))
        lines = [str(detail.get("name", "?")) + " (" + state + ")"]
        description = str(detail.get("description") or "")
        if description:
            lines.append("الوصف: " + description[:300])
        instructions = str(detail.get("instructions") or "")
        if instructions:
            lines.append("التعليمات: " + instructions[:500])
        conversations = detail.get("conversation_ids") or []
        lines.append("المحادثات المرتبطة: " + str(len(conversations)))
        attachments = detail.get("attachments") or []
        lines.append("المرفقات: " + str(len(attachments)))
        links = detail.get("links") or []
        lines.append("المراجع: " + str(len(links)))
        updated = str(detail.get("updated_at") or "")[:16]
        if updated:
            lines.append("آخر تحديث: " + updated)
        return "\n".join(lines)


def build_projects_panel(parent=None) -> QFrame:
    """لوحة Projects للقائمة الجانبية — عرض فقط، الأوامر تربطها main."""
    panel = QFrame(parent)
    panel.setObjectName("projectsPanel")
    layout = QVBoxLayout(panel)
    layout.setContentsMargins(14, 12, 14, 12)
    layout.setSpacing(8)
    title = QLabel("PROJECTS")
    title.setObjectName("eyebrow")
    projects_list = QListWidget(panel)
    projects_list.setObjectName("projectsList")
    projects_list.setAlternatingRowColors(True)
    note = QLabel("الذاكرة عامة ومشتركة — المشروع يضيف تعليماته وسياقه فقط")
    note.setObjectName("sideNote")
    note.setWordWrap(True)
    layout.addWidget(title)
    layout.addWidget(projects_list, 1)
    layout.addWidget(note)
    panel.projects_list = projects_list  # type: ignore[attr-defined]
    return panel


def refresh_projects_panel(panel: QFrame, controller: ProjectsPageController,
                           include_archived: bool = False) -> None:
    """تحديث قائمة المشاريع من المخزن — فشل القراءة يُعرض بصدق ولا يسقط اللوحة."""
    if panel is None or controller is None:
        return
    projects_list = panel.findChild(QListWidget, "projectsList")
    if projects_list is None:
        return
    projects_list.clear()
    try:
        rows = controller.list(include_archived=include_archived)
    except Exception as error:
        projects_list.addItem("تعذر قراءة المشاريع: " + type(error).__name__)
        return
    if not rows:
        projects_list.addItem("لا مشاريع بعد — أنشئ مشروعك الأول.")
        return
    for row in rows:
        state = STATE_LABELS.get(str(row.get("status", "")), str(row.get("status", "")))
        projects_list.addItem(str(row.get("name", "?")) + "  (" + state + ")  ·  محادثات: "
                              + str(len(row.get("conversation_ids") or [])))


__all__ = ["ProjectsPageController", "ProjectsPageError", "build_projects_panel",
           "refresh_projects_panel", "STATE_LABELS"]
