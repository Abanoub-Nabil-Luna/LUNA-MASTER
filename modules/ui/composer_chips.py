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
    """Translate only system labels; recalled memory text and source IDs stay verbatim."""
    if panel is None:
        return
    body = panel.findChild(QLabel, "memoryPanelBody")
    if body is None:
        return
    language = active_language()
    label = lambda value: translate_text(value, language)
    if not (payload or {}).get("enabled"):
        body.setText(label("الذاكرة معطّلة لهذه الرسالة فقط — لم يُسترجع أي سياق (ولا حذف لأي بيانات)."))
        return
    items = (payload or {}).get("items") or []
    if not items:
        body.setText(label("الذاكرة مفعّلة — لا معلومات سابقة ذات صلة واضحة بهذه الرسالة."))
        return
    sources = (payload or {}).get("sources") or []
    item_count = len(items)
    conversation_count = len(sources)
    source_names = ", ".join(str(x) for x in sources[:3])
    if language == "en":
        item_word = "item" if item_count == 1 else "items"
        conversation_word = "conversation" if conversation_count == 1 else "conversations"
        header = (
            f"Retrieved {item_count} {item_word} from "
            f"{conversation_count} {conversation_word}: {source_names}"
        )
    else:
        header = (
            f"استُرجع {item_count} عنصرًا من "
            f"{conversation_count} محادثة: {source_names}"
        )
    lines = [header]
    for item in items[:5]:
        if item.get("conflict"):
            prefix = label("⚠️ متعارضة")
        elif item.get("superseded"):
            prefix = label("♻️ استُبدلت بأحدث")
        else:
            prefix = "•"
        # The timestamp, source id and recalled text are data, not UI copy.
        lines.append(prefix + " [" + str(item.get("source_session") or "")
                     + " " + str(item.get("date") or "") + "] "
                     + str(item.get("text") or "")[:120])
    if (payload or {}).get("conflicts"):
        lines.append(label("تنبيه: توجد معلومات متعارضة — الأحدث هو المعتمد."))
    body.setText("\n".join(lines))


def update_team_panel(panel: QFrame, team_status: dict) -> None:
    """Translate generated labels while preserving team IDs, roles and review text."""
    if panel is None:
        return
    body = panel.findChild(QLabel, "teamPanelBody")
    if body is None:
        return
    if not team_status:
        body.setText(translate_text("لا يوجد فريق نشط.", active_language()))
        return
    language = active_language()
    label = lambda value: translate_text(value, language)
    lines = [
        label("الفريق ") + str(team_status.get("id", "?"))
        + label(" — الحالة: ") + translate_text(str(team_status.get("status", "?")), language)
    ]
    for task in team_status.get("tasks", []):
        dependencies = len(task.get("depends_on", []) or [])
        lines.append(
            "• " + str(task.get("role", "?")) + " — "
            + translate_text(str(task.get("state", "?")), language)
            + label(" (اعتماديات: ") + str(dependencies) + ")"
        )
    review = str(team_status.get("review_output") or "")
    if review:
        lines.append(label("المراجعة: ") + review[:200])
    note = str(team_status.get("note") or "")
    if note:
        lines.append(label("ملاحظة: ") + note[:200])
    body.setText("\n".join(lines))


def update_team_providers(panel: QFrame, availability: dict) -> None:
    if panel is None:
        return
    body = panel.findChild(QLabel, "teamPanelBody")
    if body is None:
        return
    language = active_language()
    label = lambda value: translate_text(value, language)
    if not availability or not availability.get("roles"):
        text = label("لا توجد معلومات مزودين — راجع إعداد LOKY_TASK_PROVIDER_MAP.")
    else:
        roles = availability.get("roles", [])
        ready = [row for row in roles if row.get("ready")]
        distinct = sorted({str(row.get("provider", "")) for row in ready})
        lines = [
            label("المزودون الجاهزون: ") + str(len(distinct))
            + label(" — الأدوار الجاهزة: ") + str(len(ready)) + "/" + str(len(roles))
        ]
        for row in roles:
            state = label(" (جاهز)") if row.get("ready") else label(" (غير جاهز)")
            lines.append("• " + str(row.get("role", "")) + " → "
                         + str(row.get("provider", "")) + state)
        if not availability.get("allow_cloud"):
            lines.append(label("وضع الخصوصية: مسارات محلية فقط."))
        text = "\n".join(lines)
    current = body.text()
    body.setText((current + "\n\n" if current else "") + text)


__all__ = ["build_composer_chips", "build_memory_panel", "build_team_panel",
           "update_memory_panel", "update_team_panel", "update_team_providers"]
