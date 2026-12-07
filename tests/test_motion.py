"""Motion module contract: import-safe, bounded durations, graceful no-ops."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import luna_design.motion as M  # noqa: E402


def test_module_exposes_public_helpers():
    for name in ('fade_in', 'slide_fade_in', 'attach_depth', 'attach_rail_motion',
                 'install_page_transition', '_clamp_ms'):
        assert hasattr(M, name), f'missing helper: {name}'


def test_durations_stay_within_snappy_bounds():
    assert M.MOTION_MAX_MS == 300
    assert M._clamp_ms(None) <= M.MOTION_MAX_MS
    assert M._clamp_ms(9999) == M.MOTION_MAX_MS
    assert M._clamp_ms(5) >= M.MOTION_MIN_MS
    for key in ('page', 'base', 'fast', 'slow', 'press'):
        if key in M.MOTION:
            assert M._clamp_ms(M.MOTION[key]) == M.MOTION[key]


def test_helpers_are_noop_safe_without_real_widgets():
    assert M.fade_in(None) is None
    assert M.slide_fade_in(None) is None
    assert M.attach_depth(None) is False
    assert M.install_page_transition(None) is False
    assert M.attach_rail_motion([]) == 0
    assert M.attach_rail_motion([None, None]) == 0

    class _Dummy:
        pass

    # Non-Qt objects must degrade silently instead of raising.
    assert M.fade_in(_Dummy()) is None
    assert M.slide_fade_in(_Dummy()) is None
    assert M.attach_depth(_Dummy()) is False
