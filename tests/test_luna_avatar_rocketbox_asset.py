from __future__ import annotations

import json
import struct
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
AVATAR = ROOT / "modules" / "avatar3d"
MODEL = AVATAR / "assets" / "LUNA.glb"

ARKIT = {
    "browDownLeft", "browDownRight", "browInnerUp", "browOuterUpLeft",
    "browOuterUpRight", "cheekPuff", "cheekSquintLeft", "cheekSquintRight",
    "eyeBlinkLeft", "eyeBlinkRight", "eyeLookDownLeft", "eyeLookDownRight",
    "eyeLookInLeft", "eyeLookInRight", "eyeLookOutLeft", "eyeLookOutRight",
    "eyeLookUpLeft", "eyeLookUpRight", "eyeSquintLeft", "eyeSquintRight",
    "eyeWideLeft", "eyeWideRight", "jawForward", "jawLeft", "jawOpen", "jawRight",
    "mouthClose", "mouthDimpleLeft", "mouthDimpleRight", "mouthFrownLeft",
    "mouthFrownRight", "mouthFunnel", "mouthLeft", "mouthLowerDownLeft",
    "mouthLowerDownRight", "mouthPressLeft", "mouthPressRight", "mouthPucker",
    "mouthRight", "mouthRollLower", "mouthRollUpper", "mouthShrugLower",
    "mouthShrugUpper", "mouthSmileLeft", "mouthSmileRight", "mouthStretchLeft",
    "mouthStretchRight", "mouthUpperUpLeft", "mouthUpperUpRight", "noseSneerLeft",
    "noseSneerRight", "tongueOut",
}
VISEMES = {
    "viseme_sil", "viseme_PP", "viseme_FF", "viseme_TH", "viseme_DD",
    "viseme_kk", "viseme_CH", "viseme_SS", "viseme_nn", "viseme_RR",
    "viseme_aa", "viseme_E", "viseme_I", "viseme_O", "viseme_U",
}
REQUIRED_BONES = {
    "Hips", "Spine", "Spine1", "Spine2", "Neck", "Head", "LeftEye", "RightEye",
    "LeftShoulder", "RightShoulder", "LeftArm", "RightArm", "LeftForeArm",
    "RightForeArm", "LeftHand", "RightHand", "LeftUpLeg", "RightUpLeg",
    "LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase",
}


def _load_glb_json() -> tuple[dict, bytes]:
    if not MODEL.exists():
        pytest.skip("LUNA.glb أصل مولّد يُنزَّل وقت البناء (مستثنى من git) — غير متوفر محليًا")
    data = MODEL.read_bytes()
    assert data[:4] == b"glTF", "LUNA asset must be a binary glTF"
    magic, version, total_length = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67
    assert version == 2
    assert total_length == len(data)
    json_length, json_type = struct.unpack_from("<II", data, 12)
    assert json_type == 0x4E4F534A
    document = json.loads(data[20 : 20 + json_length].decode("utf-8").rstrip(" \x00"))
    return document, data


def test_active_luna_model_has_complete_talkinghead_rig_and_face_morphs():
    document, data = _load_glb_json()
    assert len(data) < 10 * 1024 * 1024, "Keep the default model inlineable for offline QWebEngine"
    nodes = document["nodes"]
    node_names = {node.get("name") for node in nodes}
    assert "Armature" in node_names
    assert REQUIRED_BONES <= node_names

    armature_index = next(i for i, node in enumerate(nodes) if node.get("name") == "Armature")
    active_scene = document.get("scene", 0)
    assert armature_index in document["scenes"][active_scene]["nodes"]

    assert any(
        REQUIRED_BONES <= {nodes[index]["name"] for index in skin.get("joints", [])}
        for skin in document.get("skins", [])
    ), "Required TalkingHead joints must belong to an actual GLB skin"

    meshes = document.get("meshes", [])
    assert any(mesh.get("primitives") for mesh in meshes)

    # Hair, clothes and body can be separate meshes without facial morphs.
    # Require one actual facial mesh, with every required morph, attached to
    # the complete humanoid skin rather than demanding 67 keys on every mesh.
    valid_face_meshes = []
    for mesh_index, mesh in enumerate(meshes):
        names = set(mesh.get("extras", {}).get("targetNames", []))
        for primitive in mesh.get("primitives", []):
            targets = primitive.get("targets", [])
            if not (ARKIT <= names and VISEMES <= names):
                continue
            assert len(names) == len(targets)
            attached_to_complete_skin = any(
                node.get("mesh") == mesh_index
                and isinstance(node.get("skin"), int)
                and 0 <= node["skin"] < len(document.get("skins", []))
                and REQUIRED_BONES <= {
                    nodes[index]["name"]
                    for index in document["skins"][node["skin"]].get("joints", [])
                    if 0 <= index < len(nodes) and nodes[index].get("name")
                }
                for node in nodes
            )
            if attached_to_complete_skin:
                valid_face_meshes.append(mesh_index)

    assert valid_face_meshes, "A fully skinned face mesh must carry all 52 ARKit and 15 Oculus morphs"


def test_luna_model_provenance_and_license_are_present():
    provenance = (AVATAR / "assets" / "LUNA_MODEL_PROVENANCE.md").read_text(encoding="utf-8")
    license_text = (AVATAR / "assets" / "MICROSOFT_ROCKETBOX_LICENSE.md").read_text(encoding="utf-8")
    assert "Female_Adult_07" in provenance
    assert "fc1398c2f8ba600c3676a5277684ed4f3e2731d7" in provenance
    assert "41e05337ee06a1b12dc9e76ecce07508ea7fdd1a" in provenance
    assert "MIT License" in license_text
    assert "Copyright (c) 2020 Microsoft" in license_text
