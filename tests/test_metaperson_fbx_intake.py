from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "modules" / "avatar3d" / "tools" / "blender" / "inspect-metaperson-fbx.py"
SPEC = importlib.util.spec_from_file_location("inspect_metaperson_fbx", SCRIPT)
assert SPEC and SPEC.loader
INTAKE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(INTAKE)


def _complete_names():
    return list(INTAKE.ARKIT) + list(INTAKE.AVATARSDK_VISEMES)


def test_metaperson_viseme_aliases_map_to_talkinghead_names():
    result = INTAKE._assess_facial_mesh(_complete_names(), _complete_names())
    assert result["arkit_present_count"] == 52
    assert result["visemes_present_count"] == 15
    assert result["has_all_arkit_names"]
    assert result["has_all_viseme_names"]
    assert result["mapped_channels"]["viseme_I"] == "ih"
    assert result["mapped_channels"]["viseme_O"] == "oh"
    assert result["mapped_channels"]["viseme_U"] == "ou"


def test_shape_key_matching_is_case_and_separator_insensitive():
    names = ["Eye_Blink_Left", "MOUTH-SMILE-RIGHT", "viseme-aa"]
    result = INTAKE._map_channels(names)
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


def test_mixamo_and_rig_bone_prefixes_are_normalized_without_corrupting_right_bones():
    assert INTAKE._bone("mixamorig:Hips") == "hips"
    assert INTAKE._bone("mixamorig:LeftForeArm") == "leftforearm"
    assert INTAKE._bone("rig:Hips") == "hips"
    assert INTAKE._bone("rig:RightArm") == "rightarm"
    assert INTAKE._bone("RightArm") == "rightarm"
    assert INTAKE._bone("Head") == "head"


def test_neutral_silence_viseme_does_not_fail_deformation_check():
    names = _complete_names()
    nonzero = [name for name in names if name not in {"sil", "viseme_sil"}]
    result = INTAKE._assess_facial_mesh(names, nonzero)
    assert result["facial_morphs_ready"] is True
    assert result["facial_channels_without_vertex_deformation"] == []


def test_empty_arkit_shape_is_not_accepted_as_a_real_morph():
    names = _complete_names()
    nonzero = [name for name in names if name != "mouthSmileLeft"]
    result = INTAKE._assess_facial_mesh(names, nonzero)
    assert result["has_all_arkit_names"] is True
    assert result["facial_morphs_ready"] is False
    assert result["facial_channels_without_vertex_deformation"] == ["mouthSmileLeft"]


def test_channels_split_across_meshes_do_not_form_a_valid_face_mesh():
    first = INTAKE._assess_facial_mesh(list(INTAKE.ARKIT[:26]), list(INTAKE.ARKIT[:26]))
    second = INTAKE._assess_facial_mesh(list(INTAKE.ARKIT[26:]) + list(INTAKE.VISEMES),
                                        list(INTAKE.ARKIT[26:]) + list(INTAKE.VISEMES))
    assert first["facial_morphs_ready"] is False
    assert second["facial_morphs_ready"] is False


def test_duplicate_viseme_aliases_are_not_silently_accepted():
    names = _complete_names() + ["viseme-I"]
    result = INTAKE._assess_facial_mesh(names, names)
    assert "viseme_I" in result["duplicate_channel_sources"]
    assert result["facial_morphs_ready"] is False


def test_legacy_metaperson_mobile_51_and_visemes_15_profile_is_identified():
    names = [name for name in INTAKE.ARKIT if name != "tongueOut"]
    names += [name for name in INTAKE.AVATARSDK_VISEMES if name != "sil"]
    names += ["Laughter"]
    result = INTAKE._assess_facial_mesh(names, names)

    assert result["meta_person_mobile_51_signature"] is True
    assert result["meta_person_legacy_visemes_15_signature"] is True
    assert result["arkit_present_count"] == 51
    assert result["visemes_present_count"] == 14
    assert result["known_special_face_keys"] == ["Laughter"]
    assert result["facial_morphs_ready"] is False
    assert "tongueOut" in result["missing_arkit_channels"]
    assert "viseme_sil" in result["missing_viseme_channels"]

def test_attractor_rig_prefix_is_normalized_for_talkinghead_core_bones():
    assert INTAKE._bone("rig:Hips") == "hips"
    assert INTAKE._bone("rig:LeftForeArm") == "leftforearm"
    assert INTAKE._bone("rig:RightToeBase") == "righttoebase"


def test_real_arkit_eye_look_morphs_can_supply_eye_gaze_without_eye_bones():
    names = _complete_names()
    result = INTAKE._assess_facial_mesh(names, names)

    assert result["facial_morphs_ready"] is True
    assert result["has_eye_gaze_morph_fallback"] is True
    assert set(result["eye_gaze_morph_sources"]) == set(INTAKE.EYE_GAZE_CHANNELS)


def test_eye_gaze_fallback_rejects_a_non_deforming_eye_channel():
    names = _complete_names()
    nonzero = [name for name in names if name != "eyeLookUpLeft"]
    result = INTAKE._assess_facial_mesh(names, nonzero)

    assert result["has_eye_gaze_morph_fallback"] is False
    assert result["facial_morphs_ready"] is False
