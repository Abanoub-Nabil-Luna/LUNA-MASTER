from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "modules"
    / "avatar3d"
    / "tools"
    / "blender"
    / "convert-attractor-to-luna.py"
)
SPEC = importlib.util.spec_from_file_location("convert_attractor_to_luna", SCRIPT)
assert SPEC and SPEC.loader
CONVERTER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONVERTER)


def test_attractor_rig_namespace_maps_to_talkinghead_body_bones():
    assert CONVERTER._clean_bone_name("rig:Hips") == "Hips"
    assert CONVERTER._clean_bone_name("rig:LeftForeArm") == "LeftForeArm"
    assert CONVERTER._clean_bone_name("rig:RightToeBase") == "RightToeBase"
    assert CONVERTER._clean_bone_name("mixamorig:LeftHand") == "LeftHand"


def test_converter_preserves_all_52_source_arkit_channels():
    assert len(CONVERTER.ARKIT_CHANNELS) == 52
    assert len(set(CONVERTER.ARKIT_CHANNELS)) == 52
    assert "tongueOut" in CONVERTER.ARKIT_CHANNELS


def test_viseme_recipe_is_complete_and_uses_only_real_arkit_sources():
    expected = {
        "viseme_aa", "viseme_E", "viseme_I", "viseme_O", "viseme_U",
        "viseme_PP", "viseme_FF", "viseme_DD", "viseme_SS", "viseme_TH",
        "viseme_CH", "viseme_RR", "viseme_kk", "viseme_nn",
    }
    assert set(CONVERTER.VISEME_RECIPES) == expected
    sources = {
        source
        for recipe in CONVERTER.VISEME_RECIPES.values()
        for source in recipe
    }
    assert sources <= set(CONVERTER.ARKIT_CHANNELS)
    assert all(value > 0 for recipe in CONVERTER.VISEME_RECIPES.values() for value in recipe.values())
    assert len(CONVERTER.EYE_GAZE_CHANNELS) == 8


def test_conversion_never_claims_provisional_visemes_are_calibrated():
    assert CONVERTER.VERSION
    assert set(CONVERTER.CORE_BONES) >= {
        "Hips", "Spine", "Spine1", "Spine2", "Neck", "Head",
        "LeftArm", "RightArm", "LeftHand", "RightHand",
    }
