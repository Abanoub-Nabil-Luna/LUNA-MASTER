#!/usr/bin/env python3
"""Read-only MetaPerson/AvatarSDK FBX preflight for VEIO.

Run with Blender's bundled Python:
  blender --background --python inspect-metaperson-fbx.py -- --input "C:\\path\\MetaPerson.fbx"

The imported scene is temporary. The source FBX is never saved or modified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

VERSION = "1.2.0"
EPSILON_SQUARED = 1e-12

ARKIT = (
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
)
VISEMES = (
    "viseme_sil", "viseme_PP", "viseme_FF", "viseme_TH", "viseme_DD",
    "viseme_kk", "viseme_CH", "viseme_SS", "viseme_nn", "viseme_RR",
    "viseme_aa", "viseme_E", "viseme_I", "viseme_O", "viseme_U",
)
AVATARSDK_VISEMES = {
    "sil": "viseme_sil", "PP": "viseme_PP", "FF": "viseme_FF",
    "TH": "viseme_TH", "DD": "viseme_DD", "kk": "viseme_kk",
    "CH": "viseme_CH", "SS": "viseme_SS", "nn": "viseme_nn",
    "RR": "viseme_RR", "aa": "viseme_aa", "E": "viseme_E",
    "ih": "viseme_I", "oh": "viseme_O", "ou": "viseme_U",
}
KNOWN_SPECIAL_FACE_KEYS = {"laughter"}

# Core body joints; Attractor supplies eye gaze through its real ARKit eyeLook
# morphs, which VEIO's behavior bridge already drives directly.
REQUIRED_BONES = (
    "Hips", "Spine", "Spine1", "Spine2", "Neck", "Head",
    "LeftShoulder", "RightShoulder", "LeftArm", "RightArm", "LeftForeArm",
    "RightForeArm", "LeftHand", "RightHand", "LeftUpLeg", "RightUpLeg",
    "LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase",
)
EYE_BONES = ("LeftEye", "RightEye")
EYE_GAZE_CHANNELS = (
    "eyeLookDownLeft", "eyeLookDownRight", "eyeLookInLeft", "eyeLookInRight",
    "eyeLookOutLeft", "eyeLookOutRight", "eyeLookUpLeft", "eyeLookUpRight",
)


def _key(name: str) -> str:
    return "".join(c.lower() for c in str(name) if c.isalnum())


def _bone(name: str) -> str:
    raw = str(name).strip()
    for prefix in ("mixamorig:", "armature:", "rig:", "Armature|"):
        if raw.lower().startswith(prefix.lower()):
            raw = raw[len(prefix):]
            break
    value = _key(raw)
    # Some FBX importers omit the colon in namespaced Mixamo/Armature bones.
    if value.startswith("mixamorig"):
        value = value[len("mixamorig"):]
    elif value.startswith("armature"):
        value = value[len("armature"):]
    return value


def _map_channels(names: list[str]) -> dict[str, Any]:
    expected = (*ARKIT, *VISEMES)
    direct = {_key(name): name for name in expected}
    aliases = {_key(source): target for source, target in AVATARSDK_VISEMES.items()}
    found: dict[str, list[str]] = {name: [] for name in expected}
    unmapped: list[str] = []
    known_special: list[str] = []
    for source in names:
        normalized = _key(source)
        target = direct.get(normalized) or aliases.get(normalized)
        if target:
            found[target].append(source)
        elif normalized in KNOWN_SPECIAL_FACE_KEYS:
            known_special.append(source)
        else:
            unmapped.append(source)
    missing_arkit = [name for name in ARKIT if not found[name]]
    missing_visemes = [name for name in VISEMES if not found[name]]
    return {
        "mapped_channels": {name: values[0] for name, values in found.items() if values},
        "duplicate_channel_sources": {name: values for name, values in found.items() if len(values) > 1},
        "missing_arkit_channels": missing_arkit,
        "missing_viseme_channels": missing_visemes,
        "arkit_present_count": len(ARKIT) - len(missing_arkit),
        "visemes_present_count": len(VISEMES) - len(missing_visemes),
        "known_special_face_keys": known_special,
        "unmapped_shape_keys": unmapped,
        "has_all_arkit_names": not missing_arkit,
        "has_all_viseme_names": not missing_visemes,
        "meta_person_mobile_51_signature": (
            all(found[name] for name in ARKIT if name != "tongueOut")
            and not found["tongueOut"]
        ),
        "meta_person_legacy_visemes_15_signature": (
            all(found[name] for name in VISEMES if name != "viseme_sil")
            and not found["viseme_sil"]
            and bool(known_special)
        ),
    }


def _assess_facial_mesh(shape_names: list[str], nonzero_shape_names: list[str]) -> dict[str, Any]:
    """Assess one mesh independently; never combine keys from separate meshes."""
    channels = _map_channels(shape_names)
    nonzero = set(nonzero_shape_names)
    # VEIO's GLB contract explicitly permits the silence viseme to be neutral.
    required_deformation = {
        source_name
        for target_name, source_name in channels["mapped_channels"].items()
        if target_name != "viseme_sil"
    }
    missing_deformation = sorted(required_deformation - nonzero)
    no_duplicates = not channels["duplicate_channel_sources"]
    ready = (
        channels["has_all_arkit_names"]
        and channels["has_all_viseme_names"]
        and not missing_deformation
        and no_duplicates
    )
    eye_gaze_sources = {
        target_name: channels["mapped_channels"].get(target_name)
        for target_name in EYE_GAZE_CHANNELS
    }
    eye_gaze_ready = all(
        source_name is not None and source_name in nonzero
        for source_name in eye_gaze_sources.values()
    )
    return {
        **channels,
        "facial_channels_without_vertex_deformation": missing_deformation,
        "has_unique_channel_mapping": no_duplicates,
        "eye_gaze_morph_sources": eye_gaze_sources,
        "has_eye_gaze_morph_fallback": eye_gaze_ready,
        "facial_morphs_ready": ready,
    }


def _linked_armature_names(mesh: Any) -> list[str]:
    names: list[str] = []
    parent = getattr(mesh, "parent", None)
    if parent is not None and getattr(parent, "type", None) == "ARMATURE":
        names.append(str(parent.name))
    for modifier in getattr(mesh, "modifiers", []):
        target = getattr(modifier, "object", None)
        if getattr(modifier, "type", None) == "ARMATURE" and target is not None:
            name = str(target.name)
            if name not in names:
                names.append(name)
    return names


def _armature_coverage(armature: Any) -> dict[str, Any]:
    bones = [str(bone.name) for bone in armature.data.bones]
    available = {_bone(name) for name in bones}
    missing = [name for name in REQUIRED_BONES if _bone(name) not in available]
    missing_eye_bones = [name for name in EYE_BONES if _bone(name) not in available]
    return {
        "name": str(armature.name),
        "bone_count": len(bones),
        "bones": bones,
        "required_bones_present": len(REQUIRED_BONES) - len(missing),
        "required_bones_count": len(REQUIRED_BONES),
        "missing_required_bones": missing,
        "missing_eye_bones": missing_eye_bones,
        "has_eye_bone_pair": not missing_eye_bones,
        "has_complete_talkinghead_humanoid": not missing,
    }


def _shape_report(obj: Any) -> dict[str, Any]:
    blocks = getattr(getattr(getattr(obj, "data", None), "shape_keys", None), "key_blocks", None)
    if not blocks:
        return {
            "object": obj.name, "shape_key_count": 0, "shape_keys": [],
            "nonzero_shape_keys": [], "facial_assessment": _assess_facial_mesh([], []),
        }
    basis = blocks.get("Basis") or blocks[0]
    nonzero: list[str] = []
    for block in blocks:
        if block == basis or len(block.data) != len(basis.data):
            continue
        for index, point in enumerate(block.data):
            if (point.co - basis.data[index].co).length_squared > EPSILON_SQUARED:
                nonzero.append(block.name)
                break
    names = [block.name for block in blocks]
    return {
        "object": obj.name,
        "shape_key_count": len(names),
        "shape_keys": names,
        "nonzero_shape_keys": nonzero,
        "basis_key": basis.name,
        "facial_assessment": _assess_facial_mesh(names, nonzero),
    }


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _inspect_scene(source: Path, bpy: Any) -> dict[str, Any]:
    objects = list(bpy.context.scene.objects)
    meshes = [obj for obj in objects if obj.type == "MESH"]
    armatures = [obj for obj in objects if obj.type == "ARMATURE"]
    armature_reports = {arm.name: _armature_coverage(arm) for arm in armatures}
    shape_reports = {obj.name: _shape_report(obj) for obj in meshes}

    mesh_candidates: list[dict[str, Any]] = []
    for mesh in meshes:
        shape = shape_reports[mesh.name]
        linked = _linked_armature_names(mesh)
        complete_linked = [
            name for name in linked
            if name in armature_reports and armature_reports[name]["has_complete_talkinghead_humanoid"]
        ]
        assessment = shape["facial_assessment"]
        eye_control_armatures = [
            name for name in complete_linked
            if armature_reports[name]["has_eye_bone_pair"]
        ]
        has_eye_control = (
            assessment["has_eye_gaze_morph_fallback"] or bool(eye_control_armatures)
        )
        mesh_candidates.append({
            "mesh": mesh.name,
            "vertex_count": len(getattr(mesh.data, "vertices", [])),
            "polygon_count": len(getattr(mesh.data, "polygons", [])),
            "linked_armatures": linked,
            "has_linked_complete_talkinghead_humanoid": bool(complete_linked),
            "complete_linked_armatures": complete_linked,
            "eye_control": {
                "has_eye_gaze_morph_fallback": assessment["has_eye_gaze_morph_fallback"],
                "complete_armatures_with_eye_bones": eye_control_armatures,
                "ready": has_eye_control,
            },
            "facial_assessment": assessment,
            "candidate_for_final_glb_contract": (
                assessment["facial_morphs_ready"] and bool(complete_linked) and has_eye_control
            ),
        })

    images = []
    for image in bpy.data.images:
        raw = str(getattr(image, "filepath", "") or "")
        try:
            resolved = Path(bpy.path.abspath(raw)).expanduser() if raw else None
            exists = bool(resolved and resolved.is_file())
        except (OSError, RuntimeError):
            resolved, exists = None, False
        packed = getattr(image, "packed_file", None) is not None
        images.append({
            "name": image.name, "filepath": raw,
            "resolved_path": str(resolved) if resolved else None,
            "packed": packed, "exists_on_disk": exists,
            "is_missing": bool(raw and not packed and not exists),
        })

    actions = []
    for action in bpy.data.actions:
        frame_range = getattr(action, "frame_range", None)
        actions.append({
            "name": action.name,
            "frame_start": float(frame_range[0]) if frame_range else None,
            "frame_end": float(frame_range[1]) if frame_range else None,
        })

    missing_images = [item["name"] for item in images if item["is_missing"]]
    candidate_meshes = [item for item in mesh_candidates if item["candidate_for_final_glb_contract"]]
    candidate_ready = bool(candidate_meshes) and not missing_images
    best_mesh = max(
        mesh_candidates,
        key=lambda item: (
            item["facial_assessment"]["arkit_present_count"]
            + item["facial_assessment"]["visemes_present_count"],
            item["has_linked_complete_talkinghead_humanoid"],
            item["facial_assessment"]["facial_morphs_ready"],
        ),
        default=None,
    )

    return {
        "tool": {"name": "VEIO MetaPerson FBX Preflight", "version": VERSION},
        "source": {
            "file_name": source.name, "absolute_path": str(source),
            "size_bytes": source.stat().st_size, "sha256": _sha256(source),
            "source_is_modified": False, "texture_folder": str(source.parent),
        },
        "scene": {
            "object_count": len(objects),
            "objects": [{
                "name": obj.name, "type": obj.type,
                "vertices": len(getattr(getattr(obj, "data", None), "vertices", [])),
                "polygons": len(getattr(getattr(obj, "data", None), "polygons", [])),
                "materials": [
                    mat.name for mat in getattr(getattr(obj, "data", None), "materials", []) if mat
                ],
                "parent": obj.parent.name if obj.parent else None,
                "linked_armatures": _linked_armature_names(obj) if obj.type == "MESH" else [],
            } for obj in objects],
            "armatures": armature_reports,
            "shape_key_meshes": list(shape_reports.values()),
            "facial_mesh_candidates": mesh_candidates,
            "best_facial_mesh_candidate": best_mesh,
            "images": images,
            "missing_images": missing_images,
            "animation_actions": actions,
        },
        "readiness": {
            "has_mesh": bool(meshes),
            "has_armature": bool(armatures),
            "has_candidate_face_mesh_with_all_52_arkit_and_15_visemes": bool(candidate_meshes),
            "candidate_face_mesh_names": [item["mesh"] for item in candidate_meshes],
            "textures_resolved": not missing_images,
            "candidate_for_final_glb_contract": candidate_ready,
            "license_review_required": True,
        },
        "important_note": (
            "Preflight only. Face channels must exist and deform on one mesh linked to one complete "
            "humanoid armature. Legacy Avatar SDK mobile_51 and visemes_15 exports may omit tongueOut "
            "and viseme_sil and include Laughter instead; such a file does not pass VEIO's strict "
            "52-ARKit/15-viseme GLB contract until the missing semantic channels are correctly authored. "
            "This script does not convert, rename, repair, or license-certify the FBX."
        ),
    }


def _args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(description="Read-only MetaPerson FBX preflight.")
    parser.add_argument("--input", required=True, help="Original .fbx file.")
    parser.add_argument("--output", help="JSON report path; defaults beside the FBX.")
    parser.add_argument("--skip-animation", action="store_true", help="Skip importing animation tracks.")
    return parser.parse_args(argv)


def main() -> int:
    args = _args()
    source = Path(args.input).expanduser().resolve()
    if not source.is_file() or source.suffix.lower() != ".fbx":
        print("Choose an existing .fbx file; no conversion was attempted.", file=sys.stderr)
        return 2
    output = Path(args.output).expanduser().resolve() if args.output else source.with_name(source.stem + ".veio-preflight.json")
    if output == source:
        print("The JSON report must not overwrite the source FBX.", file=sys.stderr)
        return 2
    try:
        import bpy  # type: ignore[import-not-found]
    except ImportError:
        print("Run this script with Blender's bundled Python.", file=sys.stderr)
        return 2
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(source), use_anim=not args.skip_animation)
        bpy.context.view_layer.update()
        report = _inspect_scene(source, bpy)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as error:
        print("FBX inspection failed: " + type(error).__name__ + ": " + str(error), file=sys.stderr)
        return 1
    scene = report["scene"]
    print("FBX inspection completed.")
    print("Meshes: " + str(sum(1 for obj in scene["objects"] if obj["type"] == "MESH")))
    print("Armatures: " + str(len(scene["armatures"])))
    if scene["best_facial_mesh_candidate"]:
        facial = scene["best_facial_mesh_candidate"]["facial_assessment"]
        print("Best single-mesh facial channels: " + str(facial["arkit_present_count"]) + "/52 ARKit; " + str(facial["visemes_present_count"]) + "/15 visemes")
    else:
        print("No facial mesh candidates were imported.")
    print("Candidate for final GLB validation: " + ("yes" if report["readiness"]["candidate_for_final_glb_contract"] else "no; inspect JSON report"))
    print("Report: " + str(output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
