from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

# Git blob hashes from met4citizen/TalkingHead tag v1.8.2.
EXPECTED_UPSTREAM_TOOL_BLOBS = {
    "modules/avatar3d/tools/blender/vroid/rename-vroid-bones.py": "890a296787a6f96e8f61c0c5f357052e20e60d0f",
    "modules/avatar3d/tools/blender/vroid/build-vroid-eyes.py": "2aff5218039f40674124a9e88886fd10b5e37228",
    "modules/avatar3d/tools/blender/vroid/build-vroid-shapekeys.py": "a23ee4a3c662293bec1970fa830d1247ac873b77",
}
EXPECTED_ADDON_UPSTREAM_BLOB = "aeee33ce05f5f717bc6d66850e31fa522a1541a0"
EXPECTED_APPLY_MODIFIER_LICENSE_BLOB = "2cd22414d4f3c8f168c044da1718588e1dcc456f"


def git_blob_sha(path: Path) -> str:
    content = path.read_bytes()
    header = f"blob {len(content)}".encode("ascii") + bytes([0])
    return hashlib.sha1(header + content).hexdigest()


def test_vroid_blender_tool_scripts_are_byte_identical_to_upstream() -> None:
    for relative_path, expected_sha in EXPECTED_UPSTREAM_TOOL_BLOBS.items():
        path = ROOT / relative_path
        assert path.is_file(), f"Missing vendored upstream tool: {relative_path}"
        assert git_blob_sha(path) == expected_sha, (
            f"{relative_path} changed from the audited TalkingHead v1.8.2 source"
        )


def test_talkinghead_addon_tracks_upstream_and_local_transactional_adaptation() -> None:
    manifest = json.loads(
        (ROOT / "modules/avatar3d/vendor/UPSTREAM_MANIFEST.json").read_text(
            encoding="utf-8"
        )
    )
    files = manifest["talkinghead_v1_8_2_model_preparation"]["files"]
    entry = next(
        item
        for item in files
        if item["local_path"]
        == "modules/avatar3d/tools/blender/talkinghead-addon.py"
    )
    addon_path = ROOT / entry["local_path"]
    addon = addon_path.read_text(encoding="utf-8")

    assert entry["upstream_blob_sha"] == EXPECTED_ADDON_UPSTREAM_BLOB
    assert entry["status"] == "adapted_for_transactional_safety"
    assert git_blob_sha(addon_path) == entry["local_blob_sha"]
    assert "working = target.copy()" in addon
    assert "working.data = target.data.copy()" in addon
    assert "success, error_info = apply_modifiers(context, modifiers)" in addon
    assert "if not success:" in addon
    assert "bpy.data.objects.remove(obj, do_unlink=True)" in addon
    assert "the original mesh was preserved" in addon


def test_vroid_documentation_discloses_incomplete_shapes_and_runtime_limits() -> None:
    guide = (ROOT / "modules/avatar3d/tools/blender/vroid/README.md").read_text(
        encoding="utf-8"
    )
    builder = (
        ROOT / "modules/avatar3d/tools/blender/vroid/build-vroid-shapekeys.py"
    ).read_text(encoding="utf-8")
    eyes = (
        ROOT / "modules/avatar3d/tools/blender/vroid/build-vroid-eyes.py"
    ).read_text(encoding="utf-8")
    assert "neutral placeholder" in guide
    assert "OVERRIDE = True" in builder
    assert "OVERRIDE_EXISTING = True" in eyes
    assert "OVERRIDE = True" in guide
    assert "OVERRIDE_EXISTING = True" in guide
    assert "jawForward" in builder and "tongueOut" in builder
    assert "do **not** apply Meshopt compression" in guide


def test_embedded_modifier_helper_mit_license_is_preserved_and_manifested() -> None:
    manifest = json.loads(
        (ROOT / "modules/avatar3d/vendor/UPSTREAM_MANIFEST.json").read_text(
            encoding="utf-8"
        )
    )
    components = manifest["talkinghead_v1_8_2_model_preparation"][
        "additional_embedded_components"
    ]
    component = next(
        item
        for item in components
        if item["repository"]
        == "https://github.com/przemir/ApplyModifierForObjectWithShapeKeys"
    )
    license_path = ROOT / component["local_license_path"]
    assert license_path.is_file()
    assert git_blob_sha(license_path) == EXPECTED_APPLY_MODIFIER_LICENSE_BLOB
    license_text = license_path.read_text(encoding="utf-8")
    assert "Copyright (c) 2015 Przemysław Bągard" in license_text
    assert 'THE SOFTWARE IS PROVIDED "AS IS"' in license_text
    addon = (
        ROOT / "modules/avatar3d/tools/blender/talkinghead-addon.py"
    ).read_text(encoding="utf-8")
    assert "ApplyModifierForObjectWithShapeKeys" in addon
    assert "Copyright (c) 2015 Przemysław Bągard" in addon
