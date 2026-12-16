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
from modules.ui.i18n import active_language, translate_text

REQUIRED = ("state",)


def translate_composer_panel_summary(value: str) -> str:
    """Translate panel chrome while preserving session names and model-produced text."""
    if active_language() != "en":
        return str(value or "")
    import re

    lines = str(value or "").splitlines()
    if not lines:
        return ""
    first = lines[0]

    memory_match = re.match(r"^استُرجع (\d+) عنصرًا من (\d+) محادثة: (.*)$", first)
    if memory_match:
        item_count = int(memory_match.group(1))
        conversation_count = int(memory_match.group(2))
        item_label = "item" if item_count == 1 else "items"
        conversation_label = "conversation" if conversation_count == 1 else "conversations"
        first = (
            f"Retrieved {item_count} {item_label} from "
            f"{conversation_count} {conversation_label}: {memory_match.group(3)}"
        )
        translated_lines = [first]
        for line in lines[1:]:
            if line.startswith("⚠️ متعارضة"):
                translated_lines.append("⚠️ Conflicting" + line[len("⚠️ متعارضة"):])
            elif line.startswith("♻️ استُبدلت بأحدث"):
                translated_lines.append("♻️ Superseded by newer" + line[len("♻️ استُبدلت بأحدث"):])
            elif line.startswith("تنبيه:"):
                translated_lines.append(translate_text(line, "en"))
            else:
                # Retrieved memory text and source-session names are user data.
                translated_lines.append(line)
        return "\n".join(translated_lines)

    team_match = re.match(r"^الفريق (.*?) — الحالة: (.*)$", first)
    if team_match:
        translated_lines = [
            f"Team {team_match.group(1)} — status: {translate_text(team_match.group(2), 'en')}"
        ]
        for line in lines[1:]:
            task_match = re.match(r"^• (.*?) — (.*?) \(اعتماديات: (\d+)\)$", line)
            if task_match:
                translated_lines.append(
                    f"• {task_match.group(1)} — {translate_text(task_match.group(2), 'en')} "
                    f"(Dependencies: {task_match.group(3)})"
                )
            elif line.startswith("المراجعة: "):
                translated_lines.append("Review: " + line[len("المراجعة: "):])
            elif line.startswith("ملاحظة: "):
                translated_lines.append("Note: " + line[len("ملاحظة: "):])
            else:
                translated_lines.append(line)
        return "\n".join(translated_lines)

    provider_match = re.match(r"^المزودون الجاهزون: (\d+) — الأدوار الجاهزة: (\d+)/(\d+)$", first)
    if provider_match:
        translated_lines = [
            f"Ready providers: {provider_match.group(1)} — ready roles: "
            f"{provider_match.group(2)}/{provider_match.group(3)}"
        ]
        for line in lines[1:]:
            if line.startswith("• ") and line.endswith(" (جاهز)"):
                translated_lines.append(line[:-len(" (جاهز)")] + " (ready)")
            elif line.startswith("• ") and line.endswith(" (غير جاهز)"):
                translated_lines.append(line[:-len(" (غير جاهز)")] + " (not ready)")
            else:
                translated_lines.append(translate_text(line, "en"))
        return "\n".join(translated_lines)

    return "\n".join(translate_text(line, "en") for line in lines)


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
    body.setTextFormat(Qt.TextFormat.PlainText)
    body.setTextFormat(Qt.TextFormat.PlainText)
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
    body.setTextFormat(Qt.TextFormat.PlainText)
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
        body.setText(translate_composer_panel_summary(ComposerChipState.format_memory_summary(payload or {})))


def update_team_panel(panel: QFrame, team_status: dict) -> None:
    if panel is None:
        return
    body = panel.findChild(QLabel, "teamPanelBody")
    if body is not None:
        body.setText(translate_composer_panel_summary(ComposerChipState.format_team_summary(team_status or {})))


def update_team_providers(panel: QFrame, availability: dict) -> None:
    if panel is None:
        return
    body = panel.findChild(QLabel, "teamPanelBody")
    if body is None:
        return
    text = translate_composer_panel_summary(ComposerChipState.format_providers(availability or {}))
    current = body.text()
    body.setText((current + "\n\n" if current else "") + text)


__all__ = ["build_composer_chips", "build_memory_panel", "build_team_panel",
           "update_memory_panel", "update_team_panel", "update_team_providers"]
