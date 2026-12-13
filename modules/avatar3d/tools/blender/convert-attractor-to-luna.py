#!/usr/bin/env python3
"""Convert the pinned Attractor Mechanic FBX into a VEIO/LUNA candidate GLB.

This is a candidate conversion, not visual or phoneme calibration. It never
modifies the source FBX and never replaces the default assets/LUNA.glb.
Run with Blender 4.5+:
  blender --background --python convert-attractor-to-luna.py -- \
    --input "C:\Models\attractor_mechanic_tpose.fbx" \
    --output "C:\Models\LUNA-Attractor-raw.glb"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

VERSION = "1.0.0"
SOURCE_COMMIT = "c1f1fa8f01524d60197c4d65306349e266d339cb"
SOURCE_GIT_BLOB_SHA1 = "611c60c0fca0fcc0b4dae0b7a12cc6fdce85602e"
SOURCE_SIZE_BYTES = 21690956
MAX_TEXTURE_EDGE = 1024
ARKIT_CHANNELS = (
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
CORE_BONES = (
    "Hips", "Spine", "Spine1", "Spine2", "Neck", "Head",
    "LeftShoulder", "RightShoulder", "LeftArm", "RightArm", "LeftForeArm",
    "RightForeArm", "LeftHand", "RightHand", "LeftUpLeg", "RightUpLeg",
    "LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase",
)
EYE_GAZE_CHANNELS = (
    "eyeLookDownLeft", "eyeLookDownRight", "eyeLookInLeft", "eyeLookInRight",
    "eyeLookOutLeft", "eyeLookOutRight", "eyeLookUpLeft", "eyeLookUpRight",
)

# Derived from genuine Attractor ARKit controls. These are useful starting
# poses for TalkingHead, but are explicitly provisional until visually and
# phonetically calibrated on this actual character.
VISEME_RECIPES = {
    "viseme_aa": {"jawOpen": 0.78},
    "viseme_E": {
        "mouthStretchLeft": 0.52, "mouthStretchRight": 0.52,
        "mouthUpperUpLeft": 0.22, "mouthUpperUpRight": 0.22, "jawOpen": 0.18,
    },
    "viseme_I": {
        "mouthStretchLeft": 0.38, "mouthStretchRight": 0.38,
        "mouthPressLeft": 0.20, "mouthPressRight": 0.20,
    },
    "viseme_O": {"mouthPucker": 0.78, "jawForward": 0.30, "jawOpen": 0.24},
    "viseme_U": {"mouthFunnel": 0.90, "mouthPucker": 0.28},
    "viseme_PP": {
        "mouthRollLower": 0.78, "mouthRollUpper": 0.78,
        "mouthPressLeft": 0.22, "mouthPressRight": 0.22,
    },
    "viseme_FF": {
        "mouthRollLower": 0.62, "mouthShrugUpper": 0.48,
        "mouthLowerDownLeft": 0.25, "mouthLowerDownRight": 0.25,
    },
    "viseme_DD": {
        "jawOpen": 0.22, "mouthLowerDownLeft": 0.36,
        "mouthLowerDownRight": 0.36, "mouthPressLeft": 0.18,
        "mouthPressRight": 0.18,
    },
    "viseme_SS": {
        "mouthStretchLeft": 0.58, "mouthStretchRight": 0.58,
        "mouthPressLeft": 0.24, "mouthPressRight": 0.24, "jawOpen": 0.08,
    },
    "viseme_TH": {"tongueOut": 0.58, "mouthRollUpper": 0.34, "jawOpen": 0.16},
    "viseme_CH": {"mouthFunnel": 0.42, "mouthPucker": 0.48, "jawOpen": 0.18},
    "viseme_RR": {"mouthPucker": 0.58, "jawForward": 0.42, "jawOpen": 0.10},
    "viseme_kk": {
        "jawOpen": 0.24, "mouthFunnel": 0.22,
        "mouthLowerDownLeft": 0.22, "mouthLowerDownRight": 0.22,
    },
    "viseme_nn": {
        "jawOpen": 0.14, "tongueOut": 0.22,
        "mouthLowerDownLeft": 0.20, "mouthLowerDownRight": 0.20,
    },
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _git_blob_sha1(path: Path) -> str:
    digest = hashlib.sha1()
    digest.update(("blob " + str(path.stat().st_size) + "\0").encode("utf-8"))
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _clean_bone_name(name: str) -> str:
    value = str(name)
    for prefix in ("rig:", "mixamorig:", "mixamorig", "Armature|", "Armature:"):
        if value.lower().startswith(prefix.lower()):
            value = value[len(prefix):]
            break
    return value


def _args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Original Attractor Mechanic FBX.")
    parser.add_argument("--output", required=True, help="New candidate GLB path.")
    parser.add_argument("--max-texture-edge", type=int, default=MAX_TEXTURE_EDGE)
    parser.add_argument("--force", action="store_true", help="Replace only the output GLB and report.")
    return parser.parse_args(argv)


def _find_model(bpy: Any) -> tuple[Any, Any]:
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if len(meshes) != 1:
        raise RuntimeError(f"Expected one source mesh; found {len(meshes)}.")
    mesh = meshes[0]
    armature = mesh.find_armature()
    if armature is None:
        linked = [
            modifier.object for modifier in mesh.modifiers
            if modifier.type == "ARMATURE" and modifier.object is not None
        ]
        if len(linked) == 1:
            armature = linked[0]
    if armature is None or armature.type != "ARMATURE":
        raise RuntimeError("The facial/body mesh is not linked to an Armature modifier.")
    if mesh.data.shape_keys is None:
        raise RuntimeError("The source mesh has no facial shape keys.")
    return mesh, armature


def _normalise_rig(mesh: Any, armature: Any) -> dict[str, str]:
    original_names = [bone.name for bone in armature.data.bones]
    mapping = {}
    for old in original_names:
        new = _clean_bone_name(old)
        if new != old:
            if new in {item for item in original_names if item != old}:
                raise RuntimeError(f"Bone rename collision: {old!r} -> {new!r}.")
            mapping[old] = new

    if mapping:
        bpy = __import__("bpy")
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = armature
        armature.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        for old, new in mapping.items():
            edit_bone = armature.data.edit_bones.get(old)
            if edit_bone is None:
                bpy.ops.object.mode_set(mode="OBJECT")
                raise RuntimeError(f"Missing edit bone during rename: {old}.")
            edit_bone.name = new
        bpy.ops.object.mode_set(mode="OBJECT")

        group_renames = []
        for group in mesh.vertex_groups:
            if group.name in mapping:
                group_renames.append((group, mapping[group.name]))
        for group, new in group_renames:
            if mesh.vertex_groups.get(new) is not None:
                raise RuntimeError(f"Vertex group rename collision: {group.name!r} -> {new!r}.")
            group.name = new

    available = {bone.name for bone in armature.data.bones}
    missing = [name for name in CORE_BONES if name not in available]
    if missing:
        raise RuntimeError("Missing required body bones after namespace cleanup: " + ", ".join(missing))
    armature.name = "Armature"
    armature.data.name = "Armature"
    mesh.name = "LUNA_Attractor_Body"
    return mapping


def _ensure_arkit(mesh: Any) -> list[str]:
    mesh.data.shape_keys.use_relative = True
    keys = mesh.data.shape_keys.key_blocks
    present = {key.name for key in keys}
    missing = [name for name in ARKIT_CHANNELS if name not in present]
    if missing:
        raise RuntimeError("Missing ARKit shape keys: " + ", ".join(missing))
    duplicates = [name for name in ARKIT_CHANNELS if sum(1 for key in keys if key.name == name) != 1]
    if duplicates:
        raise RuntimeError("Duplicate ARKit shape key names: " + ", ".join(duplicates))
    return list(ARKIT_CHANNELS)


def _reset_shapes(keys: Any) -> None:
    for key in keys:
        key.value = 0.0


def _create_visemes(mesh: Any) -> dict[str, Any]:
    keys = mesh.data.shape_keys.key_blocks
    names = {key.name for key in keys}
    missing_sources = sorted({
        source for recipe in VISEME_RECIPES.values() for source in recipe
        if source not in names
    })
    if missing_sources:
        raise RuntimeError("Cannot synthesize visemes; missing ARKit source keys: " + ", ".join(missing_sources))

    # Recreate only VEIO-owned generated keys; leave the original ARKit keys untouched.
    for name in list(VISEME_RECIPES) + ["viseme_sil"]:
        existing = keys.get(name)
        if existing is not None:
            mesh.shape_key_remove(existing)
    keys = mesh.data.shape_keys.key_blocks

    created = {}
    for viseme_name, recipe in VISEME_RECIPES.items():
        _reset_shapes(keys)
        for source_name, weight in recipe.items():
            keys[source_name].value = float(weight)
        new_key = mesh.shape_key_add(name=viseme_name, from_mix=True)
        new_key.slider_min = 0.0
        new_key.slider_max = 1.0
        created[viseme_name] = {
            "sources": recipe,
            "vertex_delta_count": _shape_delta_count(mesh, new_key),
        }
        _reset_shapes(mesh.data.shape_keys.key_blocks)

    # Silence is intentionally an all-zero target. VEIO's contract allows this
    # one neutral channel and the GLB sparse optimizer will encode it as zero-cost.
    silence = mesh.shape_key_add(name="viseme_sil", from_mix=True)
    silence.slider_min = 0.0
    silence.slider_max = 1.0
    created["viseme_sil"] = {"sources": {}, "vertex_delta_count": 0}
    _reset_shapes(mesh.data.shape_keys.key_blocks)

    invalid = [name for name, info in created.items()
               if name != "viseme_sil" and info["vertex_delta_count"] <= 0]
    if invalid:
        raise RuntimeError("Generated visemes with no vertex movement: " + ", ".join(invalid))
    return created


def _shape_delta_count(mesh: Any, key: Any, epsilon: float = 1e-7) -> int:
    keys = mesh.data.shape_keys.key_blocks
    basis = keys.get("Basis") or keys[0]
    if len(key.data) != len(basis.data):
        return 0
    moved = 0
    for base_point, target_point in zip(basis.data, key.data):
        delta = target_point.co - base_point.co
        if delta.length_squared > epsilon * epsilon:
            moved += 1
    return moved


def _resize_and_pack_textures(bpy: Any, max_edge: int) -> list[dict[str, Any]]:
    if max_edge < 256 or max_edge > 4096:
        raise ValueError("--max-texture-edge must be between 256 and 4096.")
    reports = []
    for image in list(bpy.data.images):
        if image.source != "FILE" and image.source != "GENERATED":
            continue
        before = [int(image.size[0]), int(image.size[1])]
        if max(before) > max_edge and min(before) > 0:
            ratio = max_edge / float(max(before))
            width = max(1, int(round(before[0] * ratio)))
            height = max(1, int(round(before[1] * ratio)))
            image.scale(width, height)
        after = [int(image.size[0]), int(image.size[1])]
        try:
            image.pack()
        except Exception as error:
            raise RuntimeError(f"Could not pack imported texture {image.name!r}: {error}") from error
        reports.append({
            "name": image.name,
            "before": before,
            "after": after,
            "packed": image.packed_file is not None,
        })
    missing = [item["name"] for item in reports if not item["packed"]]
    if missing:
        raise RuntimeError("Textures failed to pack: " + ", ".join(missing))
    return reports


def _validate_face_and_eye_controls(mesh: Any, armature: Any) -> dict[str, Any]:
    key_blocks = mesh.data.shape_keys.key_blocks
    missing = [name for name in ARKIT_CHANNELS if key_blocks.get(name) is None]
    if missing:
        raise RuntimeError("Missing ARKit face channels: " + ", ".join(missing))
    bad_eyes = [name for name in EYE_GAZE_CHANNELS
                if _shape_delta_count(mesh, key_blocks[name]) <= 0]
    if bad_eyes:
        raise RuntimeError("Eye bones are absent and eye-gaze ARKit channels are not deforming: " + ", ".join(bad_eyes))
    return {
        "arkit_channels": len(ARKIT_CHANNELS),
        "eye_gaze_morph_fallback": EYE_GAZE_CHANNELS,
        "eye_bones_present": [
            name for name in ("LeftEye", "RightEye")
            if name in {bone.name for bone in armature.data.bones}
        ],
    }


def _ensure_upright(bpy_module: Any) -> None:
    """Rotate a lying-down FBX import into Blender's Z-up world.

    Blender 5.0's rewritten FBX importer no longer rotates Y-up skeletons into
    the Z-up scene (Blender 4.5 did). Detect the pose from the rig: when the
    head sits along +Y instead of +Z, rotate every root object +90° around X.
    The structural validator cannot catch this, so this check is mandatory
    before export.
    """
    armature = next((o for o in bpy_module.context.scene.objects if o.type == "ARMATURE"), None)
    if armature is None:
        return
    head = next((b for b in armature.pose.bones if "head" in b.name.lower()), None)
    foot = next((b for b in armature.pose.bones if "foot" in b.name.lower()), None)
    if head is None or foot is None:
        return
    head_world = armature.matrix_world @ head.head
    foot_world = armature.matrix_world @ foot.head
    if head_world.z > foot_world.z:
        return
    from math import pi

    from mathutils import Matrix

    rotation = Matrix.Rotation(pi / 2.0, 4, "X")
    for obj in bpy_module.context.scene.objects:
        if obj.parent is None and obj.type in {"ARMATURE", "MESH"}:
            obj.matrix_world = rotation @ obj.matrix_world
    bpy_module.context.view_layer.update()


def convert(args: argparse.Namespace) -> dict[str, Any]:
    import bpy

    source = Path(args.input).expanduser().resolve(strict=True)
    output = Path(args.output).expanduser().resolve()
    if source.suffix.lower() != ".fbx" or output.suffix.lower() != ".glb":
        raise ValueError("Source must be .fbx and output must be .glb.")
    if source == output:
        raise ValueError("The GLB output cannot overwrite the original FBX.")
    report_path = output.with_suffix(output.suffix + ".conversion-report.json")
    if not args.force and (output.exists() or report_path.exists()):
        raise FileExistsError("Output GLB or report already exists; use a new path or --force.")

    if source.stat().st_size != SOURCE_SIZE_BYTES:
        raise ValueError(
            "Pinned Attractor FBX size mismatch: expected " + str(SOURCE_SIZE_BYTES) +
            ", received " + str(source.stat().st_size) + "."
        )
    source_git_blob = _git_blob_sha1(source)
    if source_git_blob != SOURCE_GIT_BLOB_SHA1:
        raise ValueError(
            "Pinned Attractor FBX Git blob mismatch: expected " + SOURCE_GIT_BLOB_SHA1 +
            ", received " + source_git_blob + "."
        )

    source_hash_before = _sha256(source)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(source), use_anim=False, use_custom_normals=True)
    bpy.context.view_layer.update()
    _ensure_upright(bpy)

    mesh, armature = _find_model(bpy)
    arkit = _ensure_arkit(mesh)
    renamed_bones = _normalise_rig(mesh, armature)
    visemes = _create_visemes(mesh)
    eye_report = _validate_face_and_eye_controls(mesh, armature)
    textures = _resize_and_pack_textures(bpy, int(args.max_texture_edge))

    # Keep the GLB focused: one body mesh, one armature, no source cameras/lights.
    bpy.ops.object.select_all(action="DESELECT")
    mesh.select_set(True)
    armature.select_set(True)
    bpy.context.view_layer.objects.active = armature

    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        bpy.ops.preferences.addon_enable(module="io_scene_gltf2")
    except Exception:
        # Blender 4.5 can ship the glTF exporter as an extension already enabled
        # by the operator registration; the real export call below is authoritative.
        pass

    bpy.ops.export_scene.gltf(
        filepath=str(output),
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_animations=False,
        export_skins=True,
        export_morph=True,
        export_morph_normal=False,
        export_morph_tangent=False,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_cameras=False,
        export_lights=False,
    )
    if not output.is_file() or output.stat().st_size < 1024:
        raise RuntimeError("Blender did not create a non-empty GLB.")
    source_hash_after = _sha256(source)
    if source_hash_after != source_hash_before:
        raise RuntimeError("Source FBX SHA-256 changed during conversion; aborting.")

    report = {
        "tool": {"name": "VEIO Attractor-to-LUNA Candidate Converter", "version": VERSION},
        "source": {
            "file": source.name,
            "upstream_commit": SOURCE_COMMIT,
            "upstream_asset_path": "assets/rigs/attractor_mechanic_tpose.fbx",
            "license": "CC0-1.0 (asset-level license register)",
            "size_bytes": source.stat().st_size,
            "git_blob_sha1": source_git_blob,
            "sha256": source_hash_before,
            "source_is_modified": False,
        },
        "output": {
            "file": output.name,
            "size_bytes": output.stat().st_size,
            "sha256": _sha256(output),
            "format": "GLB 2.0 candidate",
        },
        "rig": {
            "armature": armature.name,
            "renamed_bones": renamed_bones,
            "required_body_bones_present": list(CORE_BONES),
            "eye_control": eye_report,
        },
        "facial": {
            "original_arkit_channels": arkit,
            "original_arkit_count": len(arkit),
            "generated_visemes": visemes,
            "generated_visemes_are_provisional": True,
            "viseme_calibration_status": "not_calibrated",
        },
        "textures": {
            "maximum_edge": int(args.max_texture_edge),
            "images": textures,
        },
        "acceptance": {
            "glb_contract": "not_run_by_this_script",
            "visual_calibration": "not_run",
            "arabic_speech_calibration": "not_run",
            "windows_runtime_acceptance": "not_run",
            "default_model_replaced": False,
        },
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main() -> int:
    args = _args()
    try:
        report = convert(args)
    except Exception as error:
        print("[VEIO Attractor conversion] " + type(error).__name__ + ": " + str(error), file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("\nCandidate GLB exported. Run VEIO's sparse optimizer and strict GLB validator next.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
