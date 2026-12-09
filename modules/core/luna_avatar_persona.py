"""Map explicit VEIO TARS-style persona sliders to avatar presentation only.

This adapter never analyzes text, infers emotions, or creates memories. It only
maps the user's saved humor/bluntness/detail/formality preferences to bounded
visual-intensity multipliers.
"""
from __future__ import annotations

from typing import Any

DEFAULT_PERSONA = {
    "humor": 30,
    "bluntness": 50,
    "detail": 50,
    "formality": 30,
}


def _level(raw: Any, default: int) -> int:
    try:
        return max(0, min(100, int(raw)))
    except (TypeError, ValueError, OverflowError):
        return default


def build_avatar_persona_profile(state: dict[str, Any] | None) -> dict[str, float]:
    """Return clamped expression/head/hand multipliers for an explicit persona state."""
    values = state.get("persona", {}) if isinstance(state, dict) else {}
    if not isinstance(values, dict):
        values = {}
    humor = _level(values.get("humor"), DEFAULT_PERSONA["humor"]) / 100.0
    bluntness = _level(values.get("bluntness"), DEFAULT_PERSONA["bluntness"]) / 100.0
    detail = _level(values.get("detail"), DEFAULT_PERSONA["detail"]) / 100.0
    formality = _level(values.get("formality"), DEFAULT_PERSONA["formality"]) / 100.0

    # More humor supports warmer expressions; high formality tempers display.
    expression = 0.82 + 0.34 * humor - 0.12 * formality
    # Bluntness affects decisiveness of head cues; formality keeps them restrained.
    head = 0.86 + 0.26 * bluntness - 0.10 * formality
    # Detail increases explanatory hand movement; formality slightly reduces flourish.
    hands = 0.82 + 0.34 * detail - 0.08 * formality

    return {
        "expression": round(max(0.65, min(1.2, expression)), 3),
        "head": round(max(0.65, min(1.2, head)), 3),
        "hands": round(max(0.65, min(1.2, hands)), 3),
    }


__all__ = ["build_avatar_persona_profile", "DEFAULT_PERSONA"]
