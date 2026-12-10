from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

import pytest  # noqa: E402

from luna_control_room_layout import (  # noqa: E402
    LAYOUT_VERSION,
    ControlRoomLayoutManager,
)

PANEL_KEYS = ("ai", "avatar", "voice", "agent", "memory", "security", "device")


def make_manager(**kwargs) -> ControlRoomLayoutManager:
    return ControlRoomLayoutManager(PANEL_KEYS, **kwargs)


def test_layout_starts_all_visible_in_definition_order():
    manager = make_manager()
    assert manager.visible_keys() == list(PANEL_KEYS)
    assert manager.order == list(PANEL_KEYS)


def test_hide_and_restore_round_trip():
    manager = make_manager()
    assert manager.hide("voice") is True
    assert manager.is_hidden("voice") is True
    assert "voice" not in manager.visible_keys()
    assert manager.hide("voice") is False  # idempotent
    assert manager.restore("voice") is True
    assert manager.is_hidden("voice") is False
    assert manager.restore("voice") is False


def test_unknown_keys_are_rejected():
    manager = make_manager()
    with pytest.raises(KeyError):
        manager.hide("hologram-deck")
    with pytest.raises(KeyError):
        manager.is_hidden("hologram-deck")


def test_move_reorders_only_within_visible_panels():
    manager = make_manager()
    assert manager.move("device", -3) is True
    assert manager.visible_keys().index("device") == 0
    assert manager.move("device", -5) is False  # clamped at the edge
    manager.hide("ai")
    assert manager.move("ai", 1) is False  # hidden panels are not reordered
    assert manager.move("voice", 0) is False


def test_restore_all_reports_count():
    manager = make_manager()
    manager.hide("ai")
    manager.hide("device")
    assert manager.restore_all() == 2
    assert manager.visible_keys() == list(PANEL_KEYS)


def test_save_and_load_round_trip(tmp_path):
    path = tmp_path / "room_layout.json"
    manager = make_manager(persist_path=path)
    manager.hide("memory")
    manager.move("device", -4)
    assert manager.save() is True

    second = make_manager(persist_path=path)
    assert second.load() is True
    assert second.is_hidden("memory") is True
    assert second.visible_keys() == manager.visible_keys()
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["version"] == LAYOUT_VERSION


def test_save_without_path_reports_disabled_persistence():
    assert make_manager().save() is False
    assert make_manager().load() is False


def test_corrupted_layout_file_falls_back_to_defaults(tmp_path):
    path = tmp_path / "room_layout.json"
    path.write_text("{ not json", encoding="utf-8")
    manager = make_manager(persist_path=path)
    assert manager.load() is False
    assert manager.visible_keys() == list(PANEL_KEYS)


def test_foreign_layout_file_never_hides_everything(tmp_path):
    path = tmp_path / "room_layout.json"
    path.write_text(
        json.dumps({"version": LAYOUT_VERSION, "order": PANEL_KEYS, "hidden": list(PANEL_KEYS)}),
        encoding="utf-8",
    )
    manager = make_manager(persist_path=path)
    manager.load()
    assert manager.visible_keys()  # at least one panel stays visible


def test_load_ignores_unknown_panel_keys(tmp_path):
    path = tmp_path / "room_layout.json"
    path.write_text(
        json.dumps(
            {
                "version": LAYOUT_VERSION,
                "order": ["holo-deck", "ai", "avatar", "voice", "agent", "memory", "security", "device"],
                "hidden": ["holo-deck"],
            }
        ),
        encoding="utf-8",
    )
    manager = make_manager(persist_path=path)
    manager.load()
    assert set(manager.visible_keys()) <= set(PANEL_KEYS)
