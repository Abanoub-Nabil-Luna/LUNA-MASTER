from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"


def test_settings_exposes_persistent_auto_and_manual_avatar_performance_modes():
    from main_source import main_source as _main_source
    main = _main_source()
    assert "from luna_avatar_performance import resolve_profile" in main
    assert "PARTIAL_FEATURES.state.get('avatar_performance_mode', 'auto')" in main
    assert "settings_avatar_performance_combo.addItem('تلقائي حسب الجهاز', 'auto')" in main
    assert "settings_avatar_performance_combo.currentIndexChanged.connect(settings_avatar_performance_changed)" in main
    assert "PARTIAL_FEATURES.state['avatar_performance_mode'] = mode" in main


def test_control_room_uses_a_user_writable_persistent_layout_path():
    from main_source import main_source as _main_source
    main = _main_source()
    assert "def _control_room_layout_path():" in main
    assert "return user_root / 'VEIO' / 'control_room_layout.json'" in main
    assert "layout_path=_control_room_layout_path()" in main


def test_profile_import_and_runtime_budget_are_wired_without_extra_dependencies():
    performance = (CORE / "ui_support" / "luna_avatar_performance.py").read_text(encoding="utf-8")
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    assert "from dataclasses import asdict, dataclass, replace" in performance
    assert "resolve_profile" not in display  # The host selects the persisted mode.
    assert "def apply_performance_profile(" in display
