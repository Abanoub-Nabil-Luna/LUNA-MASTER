"""A lightweight local holographic-style VEIO control room.

The view contains no simulated telemetry: the host supplies a snapshot of real
application state and optional callbacks for navigation/actions.
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Mapping, Any

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from luna_control_room_layout import ControlRoomLayoutManager
from modules.ui.i18n import active_language, translate_text


PANEL_DEFINITIONS = (
    ("ai", "مركز الذكاء", "المزوّد والنموذج الحالي"),
    ("avatar", "LUNA AVATAR", "حالة العارض والحركة"),
    ("voice", "الصوت والاستماع", "الرد الصوتي وكلمة التنشيط"),
    ("agent", "الوكيل والمهام", "عمليات الوكيل ومجلس المراجعة"),
    ("memory", "الذاكرة", "توفر مخزن الذاكرة التكيفي"),
    ("security", "الخصوصية والأمان", "وضع الخصوصية وإيقاف الطوارئ"),
    ("device", "موارد الجهاز", "استهلاك المعالج والذاكرة"),
)

ALLOWED_TONES = {"online", "warning", "danger", "off", "neutral"}


def _tr(value: str) -> str:
    return translate_text(value, active_language())


def normalize_panel_status(value: Any) -> dict[str, str]:
    """Normalize one real status value for safe, predictable UI rendering."""
    if not isinstance(value, Mapping):
        value = {"value": str(value or "غير متاح")}
    tone = str(value.get("tone", "neutral")).strip().lower()
    if tone not in ALLOWED_TONES:
        tone = "neutral"
    status_value = str(value.get("value", "غير متاح")).strip()
    detail = str(value.get("detail", "")).strip()
    return {
        "value": status_value[:48] or "غير متاح",
        "detail": detail[:220],
        "tone": tone,
    }


class HolographicControlRoom(QDialog):
    """Non-modal glass control room that refreshes real VEIO state periodically."""

    def __init__(
        self,
        status_provider: Callable[[], Mapping[str, Any]],
        actions: Mapping[str, Callable[[], Any]] | None = None,
        parent: QWidget | None = None,
        refresh_ms: int = 1100,
        layout_path: str | Path | None = None,
    ):
        super().__init__(parent)
        self._status_provider = status_provider
        self._actions = dict(actions or {})
        self._layout = ControlRoomLayoutManager(
            [key for key, _title, _description in PANEL_DEFINITIONS],
            persist_path=layout_path,
        )
        self._layout.load()
        self._cards: dict[str, tuple[QLabel, QLabel, QLabel]] = {}
        self._action_buttons: dict[str, QPushButton] = {}
        self._timer = QTimer(self)
        self._timer.setInterval(max(500, min(5000, int(refresh_ms))))
        self._timer.timeout.connect(self.refresh)
        self.setObjectName("HolographicControlRoom")
        self.setWindowTitle("VEIO · Holographic Control Room")
        self.setModal(False)
        self.setMinimumSize(780, 570)
        self.resize(1040, 720)
        self.setStyleSheet(self._stylesheet())
        self._build_ui()
        self.refresh()

    @staticmethod
    def _stylesheet() -> str:
        return """
        QDialog#HolographicControlRoom {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #06111d, stop:0.58 #0a1b2b, stop:1 #071522);
            color: #e4f7ff;
        }
        QLabel { color: #c8e0ed; }
        QLabel#roomEyebrow { color: #69dff5; font-size: 10px; font-weight: 700; letter-spacing: 2px; }
        QLabel#roomTitle { color: #f1fbff; font-size: 28px; font-weight: 750; }
        QLabel#roomSubtitle { color: #8eafc0; font-size: 12px; }
        QLabel#roomSync { color: #6ce7c1; font-size: 10px; font-weight: 700; }
        QFrame#roomCard {
            background: rgba(12, 33, 49, 230);
            border: 1px solid #1a5168;
            border-radius: 16px;
        }
        QLabel#roomCardTitle { color: #8ec7dc; font-size: 11px; font-weight: 700; }
        QLabel#roomValue { color: #ecfbff; font-size: 22px; font-weight: 750; }
        QLabel#roomDetail { color: #91afbf; font-size: 11px; }
        QLabel#roomDot { color: #50d6f5; font-size: 15px; }
        QPushButton#roomPanelHide {
            background: transparent;
            color: #7fb6c9;
            border: 1px solid #1a5168;
            border-radius: 6px;
            font-size: 13px;
            font-weight: 700;
            padding: 0px;
        }
        QPushButton#roomPanelHide:hover { background: #17405a; color: #ffd3dc; border-color: #63d9f1; }
        QFrame#roomActions {
            background: rgba(6, 22, 35, 235);
            border: 1px solid #16445b;
            border-radius: 16px;
        }
        QPushButton#roomAction {
            background: #102b40;
            color: #d9f8ff;
            border: 1px solid #28627a;
            border-radius: 10px;
            padding: 11px 16px;
            font-size: 12px;
            font-weight: 650;
        }
        QPushButton#roomAction:hover {
            background: #17405a;
            border-color: #63d9f1;
        }
        QPushButton#roomDanger {
            background: #371d2a;
            color: #ffdce3;
            border: 1px solid #a34c69;
            border-radius: 10px;
            padding: 11px 16px;
            font-size: 12px;
            font-weight: 700;
        }
        QPushButton#roomDanger:hover { background: #522438; border-color: #ff7599; }
        QLabel#roomFeedback { color: #73d9ee; font-size: 11px; }
        """

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(16)

        header = QHBoxLayout()
        heading = QVBoxLayout()
        eyebrow = QLabel("VEIO / SYSTEMS OVERVIEW")
        eyebrow.setObjectName("roomEyebrow")
        title = QLabel(_tr("غرفة التحكم الهولوجرافية"))
        title.setObjectName("roomTitle")
        subtitle = QLabel(_tr("مركز مراقبة محلي لحالة VEIO وLUNA — البيانات تُقرأ من التطبيق نفسه."))
        subtitle.setObjectName("roomSubtitle")
        heading.addWidget(eyebrow)
        heading.addWidget(title)
        heading.addWidget(subtitle)
        header.addLayout(heading, 1)
        self._sync_label = QLabel("● LIVE SYNC")
        self._sync_label.setObjectName("roomSync")
        header.addWidget(self._sync_label, 0, Qt.AlignTop)
        root.addLayout(header)

        self._grid_host = QWidget()
        grid = QGridLayout(self._grid_host)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)
        self._card_frames: dict[str, QFrame] = {}
        self._build_cards(grid)
        root.addWidget(self._grid_host, 1)

        actions_frame = QFrame()
        actions_frame.setObjectName("roomActions")
        actions_layout = QVBoxLayout(actions_frame)
        actions_layout.setContentsMargins(14, 12, 14, 12)
        actions_layout.setSpacing(10)
        actions_heading = QLabel("QUICK CONTROLS")
        actions_heading.setObjectName("roomEyebrow")
        actions_layout.addWidget(actions_heading)
        buttons = QGridLayout()
        buttons.setHorizontalSpacing(8)
        buttons.setVerticalSpacing(8)
        action_specs = (
            ("chat", "فتح المحادثة", False),
            ("vision", "الرؤية والصور", False),
            ("agent", "الوكيل والمهام", False),
            ("settings", "الإعدادات", False),
            ("companion", "إظهار LUNA العائمة", False),
            ("skills", "إدارة المهارات", False),
            ("panels", "إظهار كل اللوحات", False),
            ("emergency", "تفعيل إيقاف الطوارئ", True),
            ("cancel_agent", "إلغاء المهمة الحالية", True),
            ("close", "إغلاق الغرفة", False),
        )
        for index, (key, label, dangerous) in enumerate(action_specs):
            button = QPushButton(_tr(label))
            button.setObjectName("roomDanger" if dangerous else "roomAction")
            button.setEnabled(key in ("close", "panels") or callable(self._actions.get(key)))
            button.clicked.connect(lambda _checked=False, action_key=key: self._run_action(action_key))
            buttons.addWidget(button, index // 4, index % 4)
            self._action_buttons[key] = button
        actions_layout.addLayout(buttons)
        self._feedback = QLabel(_tr("الحالة تتحدث تلقائيًا."))
        self._feedback.setObjectName("roomFeedback")
        actions_layout.addWidget(self._feedback)
        root.addWidget(actions_frame)

    def _build_cards(self, grid: QGridLayout) -> None:
        definitions = {
            key: (title_text, description)
            for key, title_text, description in PANEL_DEFINITIONS
        }
        visible = self._layout.visible_keys()
        for index, key in enumerate(visible):
            title_text, description = definitions[key]
            card = QFrame()
            card.setObjectName("roomCard")
            card.setContextMenuPolicy(Qt.CustomContextMenu)
            card.customContextMenuRequested.connect(
                lambda _pos, panel_key=key: self._show_panel_menu(panel_key)
            )
            layout = QVBoxLayout(card)
            layout.setContentsMargins(16, 14, 16, 14)
            layout.setSpacing(8)
            top = QHBoxLayout()
            title_label = QLabel(_tr(title_text))
            title_label.setObjectName("roomCardTitle")
            dot = QLabel("●")
            dot.setObjectName("roomDot")
            hide_button = QPushButton("–")
            hide_button.setObjectName("roomPanelHide")
            hide_button.setFixedSize(26, 22)
            hide_button.setToolTip(_tr("إخفاء اللوحة — تُستعاد من أزرار التحكم السريع"))
            hide_button.clicked.connect(
                lambda _checked=False, panel_key=key: self._set_panel_visible(panel_key, False)
            )
            top.addWidget(title_label, 1)
            top.addWidget(dot)
            top.addWidget(hide_button)
            value_label = QLabel("—")
            value_label.setObjectName("roomValue")
            detail_label = QLabel(_tr(description))
            detail_label.setObjectName("roomDetail")
            detail_label.setWordWrap(True)
            layout.addLayout(top)
            layout.addWidget(value_label)
            layout.addWidget(detail_label, 1)
            row, column = divmod(index, 3)
            grid.addWidget(card, row, column)
            self._cards[key] = (value_label, detail_label, dot)
            self._card_frames[key] = card
        if not visible:
            empty = QLabel(_tr("كل اللوحات مخفية — استخدم زر «إظهار كل اللوحات»."))
            empty.setObjectName("roomDetail")
            empty.setAlignment(Qt.AlignCenter)
            grid.addWidget(empty, 0, 0, 1, 3)

    def _set_panel_visible(self, key: str, visible: bool) -> None:
        try:
            if visible:
                self._layout.restore(key)
            else:
                self._layout.hide(key)
        except KeyError:
            return
        self._layout.save()
        self._rebuild_cards()
        self.refresh()

    def _move_panel(self, key: str, steps: int) -> None:
        if self._layout.move(key, steps):
            self._layout.save()
            self._rebuild_cards()

    def _show_panel_menu(self, key: str) -> None:
        menu = QMenu(self)
        menu.addAction(_tr("تحريك لليمين"), lambda: self._move_panel(key, 1))
        menu.addAction(_tr("تحريك لليسار"), lambda: self._move_panel(key, -1))
        menu.addSeparator()
        menu.addAction(_tr("إخفاء اللوحة"), lambda: self._set_panel_visible(key, False))
        menu.exec(QCursor.pos())

    def _rebuild_cards(self) -> None:
        self._cards.clear()
        self._card_frames.clear()
        old_layout = self._grid_host.layout()
        if old_layout is not None:
            while old_layout.count():
                item = old_layout.takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.deleteLater()
        active_layout = self._grid_host.layout()
        assert active_layout is not None
        self._build_cards(active_layout)

    def _run_action(self, key: str) -> None:
        if key == "close":
            self.close()
            return
        if key == "panels":
            if self._layout.restore_all():
                self._layout.save()
                self._rebuild_cards()
                self.refresh()
            self._feedback.setText(_tr("تم إظهار كل اللوحات."))
            return
        callback = self._actions.get(key)
        if not callable(callback):
            return
        try:
            result = callback()
            self._feedback.setText(_tr(str(result)[:180]) if result is not None else _tr("تم إرسال الأمر."))
        except Exception as error:
            self._feedback.setText(_tr("تعذر تنفيذ الأمر") + f": {type(error).__name__}")

    def refresh(self) -> None:
        try:
            snapshot = self._status_provider()
            for key, (value_label, detail_label, dot_label) in self._cards.items():
                normalized = normalize_panel_status(snapshot.get(key, {}))
                value_label.setText(_tr(normalized["value"]))
                detail_label.setText(_tr(normalized["detail"]))
                color = {
                    "online": "#54e2c2",
                    "warning": "#ffca74",
                    "danger": "#ff7895",
                    "off": "#668395",
                    "neutral": "#50d6f5",
                }[normalized["tone"]]
                dot_label.setStyleSheet(f"color: {color};")
                value_label.setStyleSheet(f"color: {color if normalized['tone'] == 'danger' else '#ecfbff'};")
            security_status = normalize_panel_status(snapshot.get("security", {}))
            agent_snapshot = snapshot.get("agent", {})
            cancel_agent_button = self._action_buttons.get("cancel_agent")
            if cancel_agent_button is not None:
                try:
                    cancel_agent_button.setEnabled(int(agent_snapshot.get("active_count", 0)) > 0)
                except (TypeError, ValueError, AttributeError):
                    cancel_agent_button.setEnabled(False)
            emergency_button = self._action_buttons.get("emergency")
            if emergency_button is not None:
                emergency_button.setText(
                    _tr("إلغاء إيقاف الطوارئ") if security_status["tone"] == "danger"
                    else _tr("تفعيل إيقاف الطوارئ")
                )
            self._sync_label.setText("● LIVE SYNC")
            self._sync_label.setStyleSheet("color: #6ce7c1;")
            self._feedback.setToolTip(_tr("آخر تحديث ناجح من حالة التطبيق."))
        except Exception as error:
            self._sync_label.setText("● SYNC WARNING")
            self._sync_label.setStyleSheet("color: #ffca74;")
            self._feedback.setText(_tr("تعذر تحديث الحالة") + f": {type(error).__name__}")

    def showEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().showEvent(event)
        self.refresh()
        self._timer.start()

    def hideEvent(self, event) -> None:  # noqa: N802 - Qt override
        # Stop polling whenever the non-modal window is hidden; restart on show.
        self._timer.stop()
        super().hideEvent(event)

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        self._timer.stop()
        self._layout.save()
        super().closeEvent(event)


__all__ = ["HolographicControlRoom", "normalize_panel_status", "PANEL_DEFINITIONS"]
