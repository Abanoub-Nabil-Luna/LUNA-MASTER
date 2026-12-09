from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from luna_avatar_persona import build_avatar_persona_profile  # noqa: E402


def test_default_persona_maps_to_neutral_bounded_avatar_profile():
    profile = build_avatar_persona_profile({})
    assert profile == {
        "expression": 0.886,
        "head": 0.96,
        "hands": 0.966,
    }
    assert all(0.65 <= value <= 1.2 for value in profile.values())


def test_humor_changes_expression_without_changing_head_or_hand_style():
    low = build_avatar_persona_profile({"persona": {"humor": 0, "bluntness": 50, "detail": 50, "formality": 30}})
    high = build_avatar_persona_profile({"persona": {"humor": 100, "bluntness": 50, "detail": 50, "formality": 30}})
    assert high["expression"] > low["expression"]
    assert high["head"] == low["head"]
    assert high["hands"] == low["hands"]


def test_detail_changes_explanatory_hand_intensity_only():
    low = build_avatar_persona_profile({"persona": {"detail": 0}})
    high = build_avatar_persona_profile({"persona": {"detail": 100}})
    assert high["hands"] > low["hands"]


def test_formality_restrains_expressions_and_gestures():
    casual = build_avatar_persona_profile({"persona": {"humor": 80, "formality": 0}})
    formal = build_avatar_persona_profile({"persona": {"humor": 80, "formality": 100}})
    assert formal["expression"] < casual["expression"]
    assert formal["hands"] < casual["hands"]


def test_corrupt_or_out_of_range_persona_values_fail_to_safe_defaults():
    profile = build_avatar_persona_profile({
        "persona": {
            "humor": "invalid",
            "bluntness": 999,
            "detail": -12,
            "formality": None,
        }
    })
    assert profile == {
        "expression": 0.878,
        "head": 1.09,
        "hands": 0.796,
    }
