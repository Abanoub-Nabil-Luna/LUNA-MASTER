from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

from luna_holographic_control_room import (  # noqa: E402
    ALLOWED_TONES,
    PANEL_DEFINITIONS,
    normalize_panel_status,
)


def test_normalize_panel_status_defaults_missing_values_safely():
    assert normalize_panel_status(None) == {
        "value": "غير متاح",
        "detail": "",
        "tone": "neutral",
    }


def test_normalize_panel_status_rejects_unknown_tones():
    result = normalize_panel_status({
        "value": "Connected",
        "detail": "Real provider status",
        "tone": "neon-rainbow",
    })
    assert result == {
        "value": "Connected",
        "detail": "Real provider status",
        "tone": "neutral",
    }


def test_normalize_panel_status_caps_untrusted_text_lengths():
    result = normalize_panel_status({
        "value": "V" * 100,
        "detail": "D" * 500,
        "tone": "online",
    })
    assert len(result["value"]) == 48
    assert len(result["detail"]) == 220
    assert result["tone"] == "online"


def test_control_room_cards_cover_live_veio_systems_without_duplicates():
    keys = [key for key, _title, _description in PANEL_DEFINITIONS]
    assert len(keys) == len(set(keys))
    assert set(keys) == {
        "ai", "avatar", "voice", "agent", "memory", "security", "device",
    }
    assert ALLOWED_TONES == {"online", "warning", "danger", "off", "neutral"}


def test_control_room_refresh_is_timer_driven_and_non_modal():
    source = (CORE / "ui_support" / "luna_holographic_control_room.py").read_text(encoding="utf-8")
    assert "self.setModal(False)" in source
    assert "self._timer.setInterval" in source
    assert "self._timer.timeout.connect(self.refresh)" in source
    assert "def showEvent(self, event)" in source
    assert "def closeEvent(self, event)" in source
    assert "setStyleSheet(\"color: #6ce7c1;\")" in source


def test_control_room_does_not_poll_while_constructed_or_hidden():
    source = (CORE / "ui_support" / "luna_holographic_control_room.py").read_text(encoding="utf-8").replace("\r\n", "\n")
    constructor = source.split("    @staticmethod\n    def _stylesheet", 1)[0]
    hide_event = source.split("    def hideEvent(self, event)", 1)[1].split(
        "    def closeEvent(self, event)", 1
    )[0]
    show_event = source.split("    def showEvent(self, event)", 1)[1].split(
        "    def hideEvent(self, event)", 1
    )[0]
    assert "self._timer.start()" not in constructor
    assert "self._timer.stop()" in hide_event
    assert "self._timer.start()" in show_event


def test_control_room_panels_are_managed_hidden_and_persisted():
    source = (CORE / "ui_support" / "luna_holographic_control_room.py").read_text(encoding="utf-8")
    assert "from luna_control_room_layout import ControlRoomLayoutManager" in source
    assert "def _build_cards" in source
    assert "def _set_panel_visible" in source
    assert "def _move_panel" in source
    assert "def _show_panel_menu" in source
    assert "def _rebuild_cards" in source
    assert "roomPanelHide" in source
    assert "إظهار كل اللوحات" in source
    assert "self._layout.save()" in source
    assert "layout_path" in source
