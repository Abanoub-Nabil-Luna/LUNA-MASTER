# -*- coding: utf-8 -*-
"""رقاقتا Memory وTeam تحت صندوق الكتابة + لوحتان منبثقتان (المرحلتان 3 و4).

نمط modules/ui/taskboard_bridge: الوحدة تبني عناصرها بنفسها بلا Qt منطق
قرارات، والحالة والتنسيق في composer_chip_state القابلة للاختبار headless.
الربط في main سطران: build_composer_chips داخل تخطيط صندوق الكتابة،
وترفيق اللوحات من TeamRuntime/MEMORY_PLUS — بلا منطق مكرر ولا أنظمة ثانية.
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QToolButton, QVBoxLayout

from composer_chip_state import ComposerChipState
from modules.ui.i18n import active_language, translate_block

REQUIRED = ("state",)


def build_composer_chips(parent=None, state: ComposerChipState | None = None,
                         on_memory_toggled=None, on_team_toggled=None) -> QFrame:
    """شريط رقاقتين صغير أسفل صندوق الكتابة — Memory وTeam بجانب بعضهما."""
    chip_state = state or ComposerChipState()
    bar = QFrame(parent)
    bar.setObjectName("composerChips")
    layout = QHBoxLayout(bar)
    layout.setContentsMargins(2, 2, 2, 0)
    layout.setSpacing(6)

    memory_chip = QToolButton(bar)
    memory_chip.setObjectName("memory_chip")
    memory_chip.setText("🧠 Memory")
    memory_chip.setCheckable(True)
    memory_chip.setChecked(chip_state.memory_enabled)
    memory_chip.setToolTip("استخدام الذاكرة العامة لهذه الرسالة فقط — التعطيل لا يحذف أي بيانات")
    memory_chip.setCursor(Qt.PointingHandCursor)

    team_chip = QToolButton(bar)
    team_chip.setObjectName("team_chip")
    team_chip.setText("👥 Team")
    team_chip.setCheckable(True)
    team_chip.setChecked(False)
    team_chip.setToolTip("تشغيل فريق الوكلاء والمزودين لهذه المهمة فقط")
    team_chip.setCursor(Qt.PointingHandCursor)

    layout.addWidget(memory_chip)
    layout.addWidget(team_chip)
    layout.addStretch(1)

    memory_chip.toggled.connect(lambda checked: _on_memory(chip_state, checked, on_memory_toggled))
    team_chip.toggled.connect(lambda checked: _on_team(chip_state, checked, on_team_toggled))
    bar.memory_chip = memory_chip  # type: ignore[attr-defined]
    bar.team_chip = team_chip  # type: ignore[attr-defined]
    bar.chip_state = chip_state  # type: ignore[attr-defined]
    return bar


def _on_memory(state: ComposerChipState, checked: bool, callback) -> None:
    state.memory_enabled = bool(checked)
    if callable(callback):
        callback(bool(checked))


def _on_team(state: ComposerChipState, checked: bool, callback) -> None:
    state.team_enabled = bool(checked)
    if callable(callback):
        callback(bool(checked))


def build_memory_panel(parent=None) -> QFrame:
    """لوحة صغيرة: ماذا استُرجع، من أين، التعارضات — بلا إغراق."""
    panel = QFrame(parent)
    panel.setObjectName("memoryPanel")
    panel.setFixedWidth(320)
    layout = QVBoxLayout(panel)
    layout.setContentsMargins(14, 12, 14, 12)
    layout.setSpacing(8)
    title = QLabel("الذاكرة لهذه الرسالة")
    title.setObjectName("eyebrow")
    body = QLabel()
    body.setObjectName("memoryPanelBody")
    body.setWordWrap(True)
    body.setTextInteractionFlags(Qt.TextBrowserInteraction)
    body.setAlignment(Qt.AlignTop)
    note = QLabel("التعطيل لهذه الرسالة فقط — بلا حذف، والاسترجاع عبر الذاكرة العامة المشتركة")
    note.setObjectName("sideNote")
    note.setWordWrap(True)
    layout.addWidget(title)
    layout.addWidget(body, 1)
    layout.addWidget(note)
    panel.hide()
    panel.memory_body = body  # type: ignore[attr-defined]
    return panel


def build_team_panel(parent=None) -> QFrame:
    """لوحة صغيرة: أدوار الفريق وحالات المهام والمراجعة."""
    panel = QFrame(parent)
    panel.setObjectName("teamPanel")
    panel.setFixedWidth(320)
    layout = QVBoxLayout(panel)
    layout.setContentsMargins(14, 12, 14, 12)
    layout.setSpacing(8)
    title = QLabel("فريق الوكلاء لهذه المهمة")
    title.setObjectName("eyebrow")
    body = QLabel()
    body.setObjectName("teamPanelBody")
    body.setWordWrap(True)
    body.setTextInteractionFlags(Qt.TextBrowserInteraction)
    body.setAlignment(Qt.AlignTop)
    note = QLabel("الفريق يعمل عبر المنسق الواحد والذاكرة العامة — لا موجّه ثانٍ")
    note.setObjectName("sideNote")
    note.setWordWrap(True)
    layout.addWidget(title)
    layout.addWidget(body, 1)
    layout.addWidget(note)
    panel.hide()
    panel.team_body = body  # type: ignore[attr-defined]
    return panel


def update_memory_panel(panel: QFrame, payload: dict) -> None:
    """تحديث نص لوحة الذاكرة من الحمولة المبنية في ComposerChipState."""
    if panel is None:
        return
    body = panel.findChild(QLabel, "memoryPanelBody")
    if body is not None:
        body.setText(translate_block(ComposerChipState.format_memory_summary(payload or {}), active_language()))


def update_team_panel(panel: QFrame, team_status: dict) -> None:
    if panel is None:
        return
    body = panel.findChild(QLabel, "teamPanelBody")
    if body is not None:
        summary = ComposerChipState.format_team_summary(team_status or {})
    if active_language() == "en":
        summary = summary.replace(" (اعتماديات: ", " (Dependencies: ")
    body.setText(translate_block(summary, active_language()))


def update_team_providers(panel: QFrame, availability: dict) -> None:
    if panel is None:
        return
    body = panel.findChild(QLabel, "teamPanelBody")
    if body is None:
        return
    text = ComposerChipState.format_providers(availability or {})
    current = body.text()
    body.setText(translate_block((current + "\n\n" if current else "") + text, active_language()))


__all__ = ["build_composer_chips", "build_memory_panel", "build_team_panel",
           "update_memory_panel", "update_team_panel", "update_team_providers"]
