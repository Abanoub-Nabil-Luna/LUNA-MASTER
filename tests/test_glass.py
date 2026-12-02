from pathlib import Path

from luna_design import glass


def test_resolve_windows11_build_uses_acrylic():
    assert glass.resolve_backdrop(22631) == 'acrylic'
    assert glass.resolve_backdrop(22000) == 'acrylic'


def test_resolve_windows10_build_uses_blur_behind():
    assert glass.resolve_backdrop(19045) == 'blur_behind'
    assert glass.resolve_backdrop(10240) == 'blur_behind'


def test_resolve_older_systems_fall_back_to_simulate():
    assert glass.resolve_backdrop(9600) == 'simulate'
    assert glass.resolve_backdrop(0) == 'simulate'


def test_resolve_env_override_disables_glass():
    assert glass.resolve_backdrop(22631, '0') == 'off'
    assert glass.resolve_backdrop(22631, 'off') == 'off'


def test_resolve_env_override_forces_simulate():
    assert glass.resolve_backdrop(22631, 'simulate') == 'simulate'
    assert glass.resolve_backdrop(19045, 'sim') == 'simulate'


def test_apply_is_safe_noop_on_non_windows(monkeypatch):
    monkeypatch.setattr(glass.sys, 'platform', 'linux')

    class _FakeWindow:
        def setAttribute(self, *args, **kwargs):
            raise AssertionError('setAttribute must not run on non-Windows')

        def winId(self):
            raise AssertionError('winId must not run on non-Windows')

    assert glass.apply(_FakeWindow(), dark=False) == ''
    assert glass.refresh(_FakeWindow(), dark=False) is False


def test_apply_returns_empty_when_glass_disabled(monkeypatch):
    monkeypatch.setattr(glass, 'windows_build', lambda: 22631)
    monkeypatch.setattr(glass.sys, 'platform', 'win32')
    monkeypatch.setattr(glass.os, 'environ', {'LUNA_GLASS': '0'})

    class _FakeWindow:
        def setAttribute(self, *args, **kwargs):
            raise AssertionError('setAttribute must not run when glass is off')

    assert glass.apply(_FakeWindow(), dark=False) == ''


def test_accent_policy_struct_layout_matches_win32():
    assert glass.ctypes.sizeof(glass._AccentPolicy) == 16
    assert [name for name, _ in glass._AccentPolicy._fields_] == [
        'AccentState', 'AccentFlags', 'GradientColor', 'AnimationId']
    assert glass.ctypes.sizeof(glass._WindowCompositionAttributeData) >= 16


def test_tint_argb_produces_abgr_gradient_color():
    value = glass.tint_argb('#f8f6f1', 130)
    assert value == (0xF1 << 16) | (0xF6 << 8) | 0xF8 | (130 << 24)
    assert glass.tint_argb('#zzzzzz', 130) == glass.tint_argb('#ffffff', 130)
    assert glass.tint_argb('#000000', 999) >> 24 == 255
    assert glass.tint_argb('#000000', -5) >> 24 == 0


def test_glass_background_qss_only_for_active_modes():
    light = glass.glass_background_qss('acrylic', '#f8f6f1', dark=False)
    assert light.startswith('#appWindow {')
    assert 'rgba(248, 246, 241,' in light
    dark = glass.glass_background_qss('blur_behind', '#0c121d', dark=True)
    assert 'rgba(12, 18, 29,' in dark
    assert glass.glass_background_qss('off', '#ffffff', dark=False) == ''
    assert glass.glass_background_qss('simulate', '#ffffff', dark=False) == ''


def test_main_wires_glass_into_startup_and_theme_apply():
    source = (Path(__file__).resolve().parents[1] / 'main.py').read_text(encoding='utf-8')
    assert 'from luna_design import glass as _glass' in source
    assert 'GLASS_MODE = _glass.apply(window' in source
    assert '_glass.glass_background_qss(GLASS_MODE' in source
    assert '_glass.refresh(window' in source
