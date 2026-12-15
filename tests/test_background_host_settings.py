# -*- coding: utf-8 -*-
"""اختبارات تفضيل تشغيل مركز المهام الخلفية وعقود ربط الإعدادات في main.py."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_pref_defaults_to_off_when_file_missing_or_corrupt(tmp_path):
    from modules.host.veio_background_host import load_background_host_pref
    assert load_background_host_pref(tmp_path / "missing.json") is False
    bad = tmp_path / "bad.json"
    bad.write_text("not json{", encoding="utf-8")
    assert load_background_host_pref(bad) is False
    wrong = tmp_path / "wrong.json"
    wrong.write_text(json.dumps(["enabled"]), encoding="utf-8")
    assert load_background_host_pref(wrong) is False


def test_env_value_overrides_pref(tmp_path):
    from modules.host.veio_background_host import load_background_host_pref
    assert load_background_host_pref(tmp_path / "missing.json", env_value="1") is True
    assert load_background_host_pref(tmp_path / "missing.json", env_value="0") is False
    assert load_background_host_pref(tmp_path / "missing.json", env_value=" 1 ") is True


def test_save_then_load_roundtrip_is_atomic(tmp_path):
    from modules.host.veio_background_host import load_background_host_pref, save_background_host_pref
    target = tmp_path / "settings" / "background_host.json"
    assert save_background_host_pref(target, True) is True
    assert load_background_host_pref(target) is True
    assert save_background_host_pref(target, False) is True
    assert load_background_host_pref(target) is False
    payload = json.loads(target.read_text(encoding="utf-8"))
    assert set(payload) == {"enabled", "updated_at"}
    assert not list(tmp_path.glob("*.tmp")), "الحفظ الذري لا يترك ملفات مؤقتة"


def _main() -> str:
    pytest.importorskip("main_source")
    from main_source import main_source
    return main_source()


def test_main_has_settings_toggle_not_env_only():
    main = _main()
    assert "_background_host_pref_enabled()" in main
    assert "if _background_host_pref_enabled():\n    _start_background_host()" in main
    assert "def _start_background_host() -> bool:" in main
    assert "def _stop_background_host() -> bool:" in main
    assert "def _toggle_background_host_from_settings() -> None:" in main
    assert "background_tasks_toggle_button.clicked.connect(_toggle_background_host_from_settings)" in main
    assert "settings_general_layout" in main
    assert "'المهام الخلفية والجدولة'" in main
    assert "_set_background_host_pref(True)" in main
    assert "_set_background_host_pref(False)" in main


def test_stop_releases_panel_and_globals_contract():
    main = _main()
    assert "chat_layout.removeWidget(panel)" in main
    assert "_background_host = _task_board = _source_registry = None" in main
    assert "app.aboutToQuit.connect(_shutdown_background_host)" in main
