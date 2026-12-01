# Phase 4: UI — font-scale engine (single source of truth in luna_design)
# and keyboard shortcuts wiring in main.py.
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'modules' / 'core'))

import luna_design as D  # noqa: E402
import lok_ui_kit as UI  # noqa: E402
from luna_design.qss import _FONT_SIZE_RE  # noqa: E402


def _sizes(qss_text):
    return [int(n) for n in _FONT_SIZE_RE.findall(qss_text)]


def test_font_scale_clamping():
    assert UI.clamp_font_scale(1.15) == 1.15
    assert UI.clamp_font_scale('1.3') == 1.3
    assert UI.clamp_font_scale(0.3) == UI.FONT_SCALE_MIN
    assert UI.clamp_font_scale(9.9) == UI.FONT_SCALE_MAX
    assert UI.clamp_font_scale('garbage') == 1.0
    assert UI.clamp_font_scale(None) == 1.0


def test_window_qss_scales_every_font_size():
    normal = _sizes(D.window_qss('dark', 'azure'))
    scaled = _sizes(D.window_qss('dark', 'azure', 1.3))
    assert normal and len(normal) == len(scaled)
    for base, big in zip(normal, scaled):
        assert big == max(9, round(base * 1.3))
        assert big > base


def test_window_qss_identity_at_default_scale():
    assert D.window_qss('dark', 'azure') == D.window_qss('dark', 'azure', 1.0)


def test_font_scale_floor_for_small_sizes():
    tiny = D.window_qss('dark', 'azure', 0.9)
    assert all(n >= 9 for n in _sizes(tiny))


def test_font_scale_persists_across_theme_switch():
    D.set_theme('dark', 'azure', 1.3)
    kept = D.set_theme('light', 'teal')
    assert D.font_scale() == 1.3
    assert _sizes(kept) == _sizes(D.window_qss('light', 'teal', 1.3))
    D.set_theme('dark', 'azure', 1.0)
    assert D.font_scale() == 1.0


def test_palette_is_not_affected_by_font_scale():
    p1 = D.build_theme('dark', 'azure')
    D.set_theme('dark', 'azure', 1.4)
    p2 = D.palette()
    assert p1 == p2
    D.set_theme('dark', 'azure', 1.0)


def test_composer_and_menu_qss_accept_font_scale():
    for scale in (0.9, 1.0, 1.3):
        assert 'QFrame#composer' in D.composer_qss(True, 'dark', 'azure', scale)
        assert 'QMenu' in D.menu_qss('dark', 'azure', scale)


def test_scaled_qss_covers_all_themes_and_accents():
    for theme in ('dark', 'light'):
        for accent in D.ACCENT_PRESETS:
            qss_text = D.window_qss(theme, accent, 1.15)
            assert 'font-size: 16px' in qss_text  # 14 * 1.15 = 16.1 -> 16
            assert '#composer' in qss_text and '#topbar' in qss_text


def test_lok_ui_kit_set_theme_passes_scale():
    q1 = UI.set_theme('dark', 'azure', 1.0)
    q2 = UI.set_theme('dark', 'azure', 1.3)
    assert _sizes(q1) != _sizes(q2)
    UI.set_theme('dark')


def test_main_wires_font_scale_and_shortcuts():
    src = Path(ROOT / 'main.py').read_text(encoding='utf-8')
    assert 'QShortcut, QKeySequence' in src
    assert 'def apply_font_scale(value):' in src
    assert 'def bump_font_scale(direction):' in src
    assert "PARTIAL_FEATURES.state.get('font_scale', 1.0)" in src
    assert "PARTIAL_FEATURES.state['font_scale'] = scale" in src
    for key in ('Ctrl+N', 'Ctrl+F', 'Ctrl+L', 'Ctrl+,', 'Ctrl+=', 'Ctrl+-', 'Ctrl+0', 'Esc'):
        assert f"_shortcut('{key}'" in src, f'missing shortcut: {key}'
    assert 'settings_font_combo.currentIndexChanged.connect(settings_font_changed)' in src
    assert 'UI.set_theme(_resolve_theme_name(), _active_accent_name(), scale)' in src


def test_font_scale_steps_and_labels_consistent():
    src = Path(ROOT / 'main.py').read_text(encoding='utf-8')
    assert "FONT_SCALE_STEPS = (0.9, 1.0, 1.15, 1.3)" in src
    assert "settings_font_combo.addItem(_font_label)" in src
