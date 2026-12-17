"""Regression coverage for the Qt fallback avatar's normalized numeric inputs."""

from lok_visual_avatar import _clamp


def test_clamp_defaults_to_normalized_unit_interval():
    assert _clamp(-0.25) == 0.0
    assert _clamp(0.35) == 0.35
    assert _clamp(1.25) == 1.0


def test_clamp_preserves_explicit_bounds():
    assert _clamp(-5.0, -2.0, 2.0) == -2.0
    assert _clamp(5.0, -2.0, 2.0) == 2.0
