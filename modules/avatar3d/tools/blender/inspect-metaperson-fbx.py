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

VERSION = "1.0.0"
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
REQUIRED_BONES = (
    "Hips", "Spine", "Spine1", "Spine2", "Neck", "Head", "LeftEye", "RightEye",
    "LeftShoulder", "RightShoulder", "LeftArm", "RightArm", "LeftForeArm",
    "RightForeArm", "LeftHand", "RightHand", "LeftUpLeg", "RightUpLeg",
    "LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase",
)


def _key(name: str) -> str:
    return "".join(c.lower() for c in str(name) if c.isalnum())


def _bone(name: str) -> str:
    value = _key(name)
    for prefix in ("mixamorig", "armature"):
        if value.startswith(prefix):
            value = value[len(prefix):]
    return value


def _map_channels(names: list[str]) -> dict[str, Any]:
    expected = (*ARKIT, *VISEMES)
    direct = {_key(name): name for name in expected}
    aliases = {_key(source): target for source, target in AVATARSDK_VISEMES.items()}
    found: dict[str, list[str]] = {name: [] for name in expected}
    unmapped: list[str] = []
    for source in names:
        target = direct.get(_key(source)) or aliases.get(_key(source))
        if target:
            found[target].append(source)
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
        "unmapped_shape_keys": unmapped,
        "has_all_arkit_names": not missing_arkit,
        "has_all_viseme_names": not missing_visemes,
    }


def _shape_report(obj: Any) -> dict[str, Any]:
    blocks = getattr(getattr(getattr(obj, "data", None), "shape_keys", None), "key_blocks", None)
    if not blocks:
        return {"object": obj.name, "shape_key_count": 0, "shape_keys": [], "nonzero_shape_keys": []}
    basis = blocks.get("Basis") or blocks[0]
    nonzero: list[str] = []
    for block in blocks:
        if block == basis or len(block.data) != len(basis.data):
            continue
        for index, point in enumerate(block.data):
            if (point.co - basis.data[index].co).length_squared > EPSILON_SQUARED:
                nonzero.append(block.name)
                break
    return {
        "object": obj.name,
        "shape_key_count": len(blocks),
        "shape_keys": [block.name for block in blocks],
        "nonzero_shape_keys": nonzero,
        "basis_key": basis.name,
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
    shape_reports = [_shape_report(obj) for obj in meshes]
    shape_names = sorted({name for report in shape_reports for name in report["shape_keys"]})
    channels = _map_channels(shape_names)
    bones = {bone.name for armature in armatures for bone in armature.data.bones}
    normalized_bones = {_bone(name) for name in bones}
    missing_bones = [name for name in REQUIRED_BONES if _bone(name) not in normalized_bones]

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

    nonzero = {name for report in shape_reports for name in report["nonzero_shape_keys"]}
    no_deformation = sorted(
        source_name for source_name in channels["mapped_channels"].values()
        if source_name not in nonzero
    )
    actions = []
    for action in bpy.data.actions:
        frame_range = getattr(action, "frame_range", None)
        actions.append({
            "name": action.name,
            "frame_start": float(frame_range[0]) if frame_range else None,
            "frame_end": float(frame_range[1]) if frame_range else None,
        })

    missing_images = [item["name"] for item in images if item["is_missing"]]
    candidate = bool(meshes and armatures) and not missing_bones
    candidate = candidate and channels["has_all_arkit_names"] and channels["has_all_viseme_names"]
    candidate = candidate and not no_deformation and not missing_images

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
                "materials": [mat.name for mat in getattr(getattr(obj, "data", None), "materials", []) if mat],
                "parent": obj.parent.name if obj.parent else None,
            } for obj in objects],
            "armatures": {arm.name: [bone.name for bone in arm.data.bones] for arm in armatures},
            "required_humanoid_bones_present": len(REQUIRED_BONES) - len(missing_bones),
            "required_humanoid_bones_count": len(REQUIRED_BONES),
            "missing_humanoid_bones": missing_bones,
            "has_minimum_hips_and_head": {"hips", "head"}.issubset(normalized_bones),
            "shape_key_meshes": shape_reports,
            "facial_channels": channels,
            "facial_channels_without_vertex_deformation": no_deformation,
            "images": images, "missing_images": missing_images,
            "animation_actions": actions,
        },
        "readiness": {
            "has_mesh": bool(meshes), "has_armature": bool(armatures),
            "has_minimum_humanoid_rig": bool(armatures) and {"hips", "head"}.issubset(normalized_bones),
            "has_all_52_arkit_names": channels["has_all_arkit_names"],
            "has_all_15_viseme_names": channels["has_all_viseme_names"],
            "all_facial_targets_deform_vertices": not no_deformation,
            "textures_resolved": not missing_images,
            "candidate_for_final_glb_validation": candidate,
            "license_review_required": True,
        },
        "important_note": (
            "Preflight only. This script does not convert, rename, repair, or license-certify the FBX. "
            "A separate GLB must pass VEIO's final model contract and Windows visual acceptance."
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
    print("ARKit channels: " + str(scene["facial_channels"]["arkit_present_count"]) + "/52")
    print("Visemes: " + str(scene["facial_channels"]["visemes_present_count"]) + "/15")
    print("Candidate for final GLB validation: " + ("yes" if report["readiness"]["candidate_for_final_glb_validation"] else "no; inspect JSON report"))
    print("Report: " + str(output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
