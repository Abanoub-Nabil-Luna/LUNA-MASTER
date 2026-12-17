# -*- coding: utf-8 -*-
"""صفحة Projects — وحدة تحكم بلا Qt + لوحة واجهة (المرحلتان 8 و15).

المخزن veio_project_workspace.ProjectWorkspaceStore هو المالك الوحيد للبيانات
(بلا تخزين مكرر): هذه الوحدة تحكم وعرض فقط.
* ربط محادثة بمشروع عبر add_conversation كما هو.
* instructions وسياق المشروع يُقرآن من المخزن — وذاكرة المشروع (محادثاته
  السابقة ومرفقاته ومراجعه) تُسترجع وتُسجَّل عبر مساحة `memory_namespace`
  في الذاكرة الموحدة الموجودة عبر ProjectMemoryBridge، بعزل تام بين المشاريع
  ومع الحفاظ على الذاكرة العامة للمستخدم بين المحادثات.
* حذف مشروع لا يتم إلا بـconfirm صريحة — سياسة المخزن نفسها بلا تجاوز.
"""
from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from modules.ui.i18n import active_language, translate_text

from PySide6.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QVBoxLayout,
)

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
        """حذف نهائي بشرط التأكيد الصريح (عقد الصفحة: بلا confirm → False).

        حارس المخزن يرفض الطلب بلا تأكيد قبل لمس أي ملف؛ هنا يُترجم الرفض
        إلى False بلا استثناء (كما يتوقع عقد الاختبار)، ومع confirm=True
        تُمرَّر الأخطاء الحقيقية كما هي بلا إخفاء.
        """
        try:
            return bool(self.store.delete_project(project_id, confirm=confirm))
        except Exception:
            if confirm:
                raise
            return False

    @staticmethod
    def format_list(rows: list, include_archived: bool = False) -> str:
        if not rows:
            return "لا مشاريع بعد — أنشئ مشروعك الأول."
        lines = []
        for row in rows:
            state = STATE_LABELS.get(str(row.get("status", "")), str(row.get("status", "")))
            opened = str(row.get("last_opened_at") or "")[:16] or "لم يُفتح"
            rendered_state = translate_text(state, active_language())
            conversations_label = translate_text("محادثات: ", active_language())
            last_opened_label = translate_text("آخر فتح: ", active_language())
            lines.append("• " + str(row.get("name", "?")) + " (" + rendered_state + ") — "
                         + conversations_label + str(len(row.get("conversation_ids") or []))
                         + " — " + last_opened_label + opened)
        return "\n".join(lines)

    @staticmethod
    def format_detail(detail: dict) -> str:
        if not detail:
            return "لا يوجد مشروع محدد."
        state = STATE_LABELS.get(str(detail.get("status", "")), str(detail.get("status", "")))
        language = active_language()
        label = lambda value: translate_text(value, language)
        lines = [str(detail.get("name", "?")) + " (" + label(state) + ")"]
        description = str(detail.get("description") or "")
        if description:
            lines.append(label("الوصف: ") + description[:300])
        instructions = str(detail.get("instructions") or "")
        if instructions:
            lines.append(label("التعليمات: ") + instructions[:500])
        conversations = detail.get("conversation_ids") or []
        lines.append(label("المحادثات المرتبطة: ") + str(len(conversations)))
        attachments = detail.get("attachments") or []
        lines.append(label("المرفقات: ") + str(len(attachments)))
        links = detail.get("links") or []
        lines.append(label("المراجع: ") + str(len(links)))
        updated = str(detail.get("updated_at") or "")[:16]
        if updated:
            lines.append(label("آخر تحديث: ") + updated)
        return "\n".join(lines)


def build_projects_panel(parent=None) -> QFrame:
    """Compact Projects panel with an explicit per-chat project selector."""
    panel = QFrame(parent)
    panel.setObjectName("projectsPanel")
    layout = QVBoxLayout(panel)
    layout.setContentsMargins(14, 12, 14, 12)
    layout.setSpacing(8)
    title = QLabel("PROJECTS")
    title.setObjectName("eyebrow")
    project_row = QHBoxLayout()
    project_combo = QComboBox(panel)
    project_combo.setObjectName("activeProjectCombo")
    project_combo.addItem(translate_text("محادثة عامة", active_language()), "")
    create_button = QPushButton("＋ مشروع", panel)
    create_button.setObjectName("createProjectButton")
    project_row.addWidget(project_combo, 1)
    project_row.addWidget(create_button)
    projects_list = QListWidget(panel)
    projects_list.setObjectName("projectsList")
    projects_list.setAlternatingRowColors(True)
    note = QLabel("اختيار المشروع يضيف تعليماته لهذه المحادثة فقط؛ الذاكرة العامة لا تتغير.")
    note.setObjectName("sideNote")
    note.setWordWrap(True)
    layout.addWidget(title)
    layout.addLayout(project_row)
    layout.addWidget(projects_list, 1)
    layout.addWidget(note)
    panel.projects_list = projects_list  # type: ignore[attr-defined]
    panel.project_combo = project_combo  # type: ignore[attr-defined]
    panel.create_project_button = create_button  # type: ignore[attr-defined]
    return panel


def refresh_projects_panel(
    panel: QFrame,
    controller: ProjectsPageController,
    include_archived: bool = False,
    selected_project_id: str = "",
) -> None:
    """Refresh metadata and restore the active chat's project selection."""
    if panel is None or controller is None:
        return
    projects_list = panel.findChild(QListWidget, "projectsList")
    project_combo = panel.findChild(QComboBox, "activeProjectCombo")
    if projects_list is None or project_combo is None:
        return
    projects_list.clear()
    project_combo.blockSignals(True)
    project_combo.clear()
    project_combo.addItem(translate_text("محادثة عامة", active_language()), "")
    try:
        rows = controller.list(include_archived=include_archived)
    except Exception as error:
        projects_list.addItem(translate_text("تعذر قراءة المشاريع: " + type(error).__name__, active_language()))
        project_combo.blockSignals(False)
        return
    for row in rows:
        if row.get("status") != "archived":
            project_combo.addItem(str(row.get("name", translate_text("مشروع بلا اسم", active_language()))), str(row.get("id", "")))
    selected_index = project_combo.findData(str(selected_project_id or ""))
    project_combo.setCurrentIndex(selected_index if selected_index >= 0 else 0)
    project_combo.blockSignals(False)

    if not rows:
        projects_list.addItem(translate_text("لا مشاريع بعد — أنشئ مشروعك الأول.", active_language()))
        return
    for row in rows:
        state = translate_text(STATE_LABELS.get(str(row.get("status", "")), str(row.get("status", ""))), active_language())
        conversations_label = translate_text("محادثات: ", active_language())
        item = QListWidgetItem(
            str(row.get("name", "?")) + "  (" + state + ")  ·  " + conversations_label
            + str(len(row.get("conversation_ids") or []))
        )
        item.setData(Qt.UserRole, str(row.get("id", "")))
        projects_list.addItem(item)


__all__ = ["ProjectsPageController", "ProjectsPageError", "build_projects_panel",
           "refresh_projects_panel", "STATE_LABELS"]
