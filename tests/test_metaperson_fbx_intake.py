from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "modules" / "avatar3d" / "tools" / "blender" / "inspect-metaperson-fbx.py"
SPEC = importlib.util.spec_from_file_location("inspect_metaperson_fbx", SCRIPT)
assert SPEC and SPEC.loader
INTAKE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(INTAKE)


def test_metaperson_viseme_aliases_map_to_talkinghead_names():
    names = list(INTAKE.ARKIT) + list(INTAKE.AVATARSDK_VISEMES)
    result = INTAKE._map_channels(names)
    assert result["arkit_present_count"] == 52
    assert result["visemes_present_count"] == 15
    assert result["has_all_arkit_names"]
    assert result["has_all_viseme_names"]
    assert result["mapped_channels"]["viseme_I"] == "ih"
    assert result["mapped_channels"]["viseme_O"] == "oh"
    assert result["mapped_channels"]["viseme_U"] == "ou"


def test_shape_key_matching_is_case_and_separator_insensitive():
    result = INTAKE._map_channels(["Eye_Blink_Left", "MOUTH-SMILE-RIGHT", "viseme-aa"])
    assert result["mapped_channels"]["eyeBlinkLeft"] == "Eye_Blink_Left"
    assert result["mapped_channels"]["mouthSmileRight"] == "MOUTH-SMILE-RIGHT"
    assert result["mapped_channels"]["viseme_aa"] == "viseme-aa"


def test_missing_and_duplicate_channels_are_reported():
    result = INTAKE._map_channels(["eyeBlinkLeft", "Eye_Blink_Left", "PP"])
    assert result["duplicate_channel_sources"]["eyeBlinkLeft"] == ["eyeBlinkLeft", "Eye_Blink_Left"]
    assert "browDownLeft" in result["missing_arkit_channels"]
    assert "viseme_sil" in result["missing_viseme_channels"]
    assert not result["has_all_arkit_names"]
    assert not result["has_all_viseme_names"]


def test_mixamo_bone_prefixes_are_normalized():
    assert INTAKE._bone("mixamorig:Hips") == "hips"
    assert INTAKE._bone("mixamorig:LeftForeArm") == "leftforearm"
    assert INTAKE._bone("Head") == "head"
