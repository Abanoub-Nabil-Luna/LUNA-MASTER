#!/usr/bin/env python3
"""Create a separate, unmodified Blender working copy from a MetaPerson FBX.

Run with Blender's bundled Python:
  blender --background --python prepare-metaperson-workcopy.py -- --input "C:\\path\\MetaPerson.fbx"

This imports the FBX into a fresh Blender scene, packs available textures,
and saves a new .blend file plus a provenance manifest. The FBX itself is
never saved or changed. No renaming, retargeting, morph generation or repair
is performed at this stage.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

VERSION = "1.0.0"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _validate_paths(source: Path, output: Path, force: bool = False) -> tuple[Path, Path, Path]:
    source = source.expanduser().resolve(strict=True)
    output = output.expanduser().resolve()
    if not source.is_file() or source.suffix.lower() != ".fbx":
        raise ValueError("Source must be an existing .fbx file.")
    if output.suffix.lower() != ".blend":
        raise ValueError("Working-copy output must use the .blend extension.")
    if source == output:
        raise ValueError("The working copy cannot overwrite the source FBX.")
    manifest = output.with_suffix(output.suffix + ".json")
    if not force and (output.exists() or manifest.exists()):
        raise FileExistsError("Working copy or manifest already exists; choose another path or pass --force.")
    return source, output, manifest


def _import_fbx(bpy: Any, source: Path, skip_animation: bool) -> None:
    try:
        bpy.ops.import_scene.fbx(filepath=str(source), use_anim=not skip_animation)
    except Exception as error:
        raise RuntimeError(
            "Blender could not import FBX. Confirm the FBX importer is enabled in this Blender installation. "
            "No source conversion was performed."
        ) from error


def _scene_summary(bpy: Any) -> dict[str, Any]:
    objects = list(bpy.context.scene.objects)
    meshes = [obj for obj in objects if obj.type == "MESH"]
    armatures = [obj for obj in objects if obj.type == "ARMATURE"]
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
            "missing": bool(raw and not packed and not exists),
        })
    return {
        "object_count": len(objects),
        "mesh_count": len(meshes),
        "armature_count": len(armatures),
        "mesh_names": [obj.name for obj in meshes],
        "armature_names": [obj.name for obj in armatures],
        "image_count": len(images),
        "images": images,
        "missing_images": [item["name"] for item in images if item["missing"]],
        "animation_action_names": [action.name for action in bpy.data.actions],
    }


def _args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(description="Create an isolated MetaPerson Blender work copy.")
    parser.add_argument("--input", required=True, help="Original MetaPerson .fbx file.")
    parser.add_argument("--output", help="Output .blend path; defaults beside source.")
    parser.add_argument("--skip-animation", action="store_true", help="Do not import animation actions.")
    parser.add_argument("--force", action="store_true", help="Replace the chosen work copy and manifest only.")
    return parser.parse_args(argv)


def main() -> int:
    args = _args()
    source = Path(args.input)
    output = Path(args.output) if args.output else Path(args.input).with_name(Path(args.input).stem + ".veio-work.blend")
    try:
        source, output, manifest_path = _validate_paths(source, output, args.force)
    except (OSError, ValueError) as error:
        print("[VEIO work copy] " + str(error), file=sys.stderr)
        return 2

    try:
        import bpy  # type: ignore[import-not-found]
    except ImportError:
        print("[VEIO work copy] Run this script with Blender's bundled Python.", file=sys.stderr)
        return 2

    source_hash_before = _sha256(source)
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        _import_fbx(bpy, source, args.skip_animation)
        bpy.context.view_layer.update()

        # The only scene-level preparation is texture packing. Mesh geometry,
        # bone names, shape keys, weights and animation content remain untouched.
        try:
            bpy.ops.file.pack_all()
        except Exception as error:
            raise RuntimeError("Could not pack imported textures; no work copy was accepted.") from error

        summary = _scene_summary(bpy)
        bpy.context.scene["veio_source_fbx"] = source.name
        bpy.context.scene["veio_source_sha256"] = source_hash_before
        bpy.context.scene["veio_workcopy_stage"] = "unmodified_import"
        bpy.context.scene["veio_workcopy_note"] = (
            "Imported working copy only. No renaming, retargeting, morph generation or repair was performed."
        )

        output.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(output), check_existing=False)

        source_hash_after = _sha256(source)
        if source_hash_after != source_hash_before:
            raise RuntimeError("Safety check failed: the original FBX SHA-256 changed.")
        manifest = {
            "tool": {"name": "VEIO MetaPerson Work Copy", "version": VERSION},
            "source": {
                "file_name": source.name,
                "absolute_path": str(source),
                "size_bytes": source.stat().st_size,
                "sha256": source_hash_before,
                "source_is_modified": False,
            },
            "work_copy": {
                "file_name": output.name,
                "absolute_path": str(output),
                "format": "Blender .blend",
                "stage": "unmodified_import",
                "textures_packed": True,
            },
            "scene": summary,
            "next_steps": [
                "Review license and provenance before product use.",
                "Run the read-only FBX preflight report.",
                "Duplicate this .blend again before any bone or shape-key edits.",
                "Run the GLB final-model contract after a separate export.",
            ],
            "important_note": (
                "This is an editable copy of the imported source, not a repaired or production-ready model. "
                "The original FBX was not saved by Blender."
            ),
        }
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as error:
        print("[VEIO work copy] " + type(error).__name__ + ": " + str(error), file=sys.stderr)
        return 1

    print("[VEIO work copy] Created isolated .blend working copy.")
    print("[VEIO work copy] Meshes: " + str(summary["mesh_count"]))
    print("[VEIO work copy] Armatures: " + str(summary["armature_count"]))
    print("[VEIO work copy] Missing images: " + str(len(summary["missing_images"])))
    print("[VEIO work copy] Source FBX SHA-256 unchanged: " + source_hash_after)
    print("[VEIO work copy] Work copy: " + str(output))
    print("[VEIO work copy] Manifest: " + str(manifest_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
