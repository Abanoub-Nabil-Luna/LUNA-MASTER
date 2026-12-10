"""Safety and persistence tests for LUNA's local VRM model store."""
import json
import struct
from pathlib import Path

import pytest

from luna_vrm_renderer import AvatarModelError, LunaAvatarModelStore


def _write_glb(
    path: Path,
    *,
    extension_name: str = "VRMC_vrm",
    include_humanoid: bool = True,
    external_uri: str | None = None,
    facial_data: dict | None = None,
    morph_target_count: int = 0,
) -> Path:
    metadata = {
        "name": "LUNA Test",
        "authors": ["VEIO tests"],
        "licenseName": "Test License",
        "licenseUrl": "https://example.invalid/license",
        "otherLicenseUrl": "https://example.invalid/other",
        "copyrightInformation": "Test copyright notice",
    }
    extension = {"meta": metadata}
    if extension_name == "VRMC_vrm":
        extension["specVersion"] = "1.0"
    if include_humanoid:
        human_bones = (
            [
                {"bone": "hips", "node": 0},
                {"bone": "head", "node": 1},
            ]
            if extension_name == "VRM"
            else {
                "hips": {"node": 0},
                "head": {"node": 1},
            }
        )
        extension["humanoid"] = {"humanBones": human_bones}

    document = {
        "asset": {"version": "2.0"},
        "nodes": [{}, {}],
        "extensionsUsed": [extension_name],
        "extensions": {extension_name: extension},
    }
    if morph_target_count > 0:
        document["nodes"].append({"mesh": 0})
        document["meshes"] = [{
            "primitives": [{
                "targets": [{"POSITION": index} for index in range(morph_target_count)]
            }]
        }]
        document["accessors"] = [{} for _ in range(morph_target_count)]
    if facial_data:
        extension.update(facial_data)
    if external_uri:
        document["images"] = [{"uri": external_uri}]

    json_chunk = json.dumps(document, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    json_chunk += b" " * ((-len(json_chunk)) % 4)
    total_length = 12 + 8 + len(json_chunk)
    path.write_bytes(
        struct.pack("<4sII", b"glTF", 2, total_length)
        + struct.pack("<II", len(json_chunk), 0x4E4F534A)
        + json_chunk
    )
    return path


def test_vrm_1_model_metadata_is_read_without_loading_texture_data(tmp_path):
    source = _write_glb(tmp_path / "LUNA.vrm")
    info = LunaAvatarModelStore.validate(source)

    assert info.title == "LUNA Test"
    assert info.author == "['VEIO tests']"
    assert info.spec_version == "1.0"
    assert info.file_size == source.stat().st_size
    assert info.license_name == "Test License"
    assert info.license_url == "https://example.invalid/license"
    assert info.other_license_url == "https://example.invalid/other"
    assert info.copyright_information == "Test copyright notice"


def test_legacy_vrm_0_model_is_supported(tmp_path):
    source = _write_glb(tmp_path / "LUNA-Legacy.vrm", extension_name="VRM")
    info = LunaAvatarModelStore.validate(source)
    assert info.spec_version == "0.x"


def test_regular_glb_without_vrm_extension_is_rejected(tmp_path):
    source = _write_glb(tmp_path / "not-an-avatar.vrm", extension_name="EXT_meshopt_compression")
    with pytest.raises(AvatarModelError, match="لا يحتوي"):
        LunaAvatarModelStore.validate(source)


def test_vrm_without_humanoid_skeleton_is_rejected(tmp_path):
    source = _write_glb(tmp_path / "missing-rig.vrm", include_humanoid=False)
    with pytest.raises(AvatarModelError, match="Humanoid"):
        LunaAvatarModelStore.validate(source)


def test_external_file_references_are_rejected(tmp_path):
    source = _write_glb(tmp_path / "external.vrm", external_uri="file:///C:/private/texture.png")
    with pytest.raises(AvatarModelError, match="ملف خارجي"):
        LunaAvatarModelStore.validate(source)


def test_non_self_contained_external_buffer_is_rejected(tmp_path):
    source = _write_glb(tmp_path / "external-buffer.vrm")
    document_bytes = source.read_bytes()
    chunk_header = document_bytes[12:20]
    chunk_length = struct.unpack("<I", chunk_header[:4])[0]
    document = json.loads(document_bytes[20:20 + chunk_length].decode("utf-8"))
    document["buffers"] = [{"uri": "outside.bin", "byteLength": 4}]
    chunk = json.dumps(document, separators=(",", ":")).encode("utf-8")
    chunk += b" " * ((-len(chunk)) % 4)
    source.write_bytes(
        struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(chunk))
        + struct.pack("<II", len(chunk), 0x4E4F534A)
        + chunk
    )
    with pytest.raises(AvatarModelError, match="ملف خارجي"):
        LunaAvatarModelStore.validate(source)


def test_bad_magic_and_wrong_glb_version_are_rejected(tmp_path):
    bad_magic = tmp_path / "bad-magic.vrm"
    bad_magic.write_bytes(struct.pack("<4sII", b"NOPE", 2, 32) + (b" " * 20))
    with pytest.raises(AvatarModelError, match="GLB"):
        LunaAvatarModelStore.validate(bad_magic)

    wrong_version = tmp_path / "wrong-version.vrm"
    wrong_version.write_bytes(struct.pack("<4sII", b"glTF", 1, 32) + (b" " * 20))
    with pytest.raises(AvatarModelError, match="GLB"):
        LunaAvatarModelStore.validate(wrong_version)


def test_oversized_model_is_rejected_before_parsing(tmp_path):
    source = tmp_path / "too-large.vrm"
    with source.open("wb") as stream:
        stream.truncate(LunaAvatarModelStore.MAX_MODEL_BYTES + 1)
    with pytest.raises(AvatarModelError, match="100 MB"):
        LunaAvatarModelStore.validate(source)


def test_import_copies_model_into_private_local_data_and_can_restore_it(tmp_path):
    source = _write_glb(tmp_path / "selected.vrm")
    app_root = tmp_path / "project"
    store = LunaAvatarModelStore(app_root)

    imported = store.import_model(source)
    assert Path(imported.path) == store.model_path
    assert store.model_path.is_file()
    assert store.metadata_path.is_file()
    assert store.current_model() == imported
    metadata = json.loads(store.metadata_path.read_text(encoding="utf-8"))
    assert metadata["storage"] == "local-only"
    assert metadata["source_file_name"] == "selected.vrm"
    assert store.root.parts[-2:] == ("lok_data", "avatar_models")


def test_invalid_model_is_never_copied_into_user_data(tmp_path):
    source = tmp_path / "invalid.vrm"
    source.write_bytes(b"not a VRM")
    store = LunaAvatarModelStore(tmp_path / "project")

    with pytest.raises(AvatarModelError):
        store.import_model(source)

    assert not store.model_path.exists()
    assert not store.metadata_path.exists()


def test_removing_model_clears_only_avatar_model_files(tmp_path):
    source = _write_glb(tmp_path / "selected.vrm")
    store = LunaAvatarModelStore(tmp_path / "project")
    store.import_model(source)
    unrelated = store.root / "keep.txt"
    unrelated.write_text("keep", encoding="utf-8")

    store.remove_model()
    assert not store.model_path.exists()
    assert not store.metadata_path.exists()
    assert unrelated.read_text(encoding="utf-8") == "keep"


def test_local_viewer_uses_no_remote_scripts_or_runtime_cdn():
    root = Path(__file__).resolve().parents[1]
    html = (root / "assets" / "luna_avatar" / "index.html").read_text(encoding="utf-8")
    source = (root / "tools" / "luna-vrm-viewer" / "src" / "main.js").read_text(encoding="utf-8")
    assert "viewer.bundle.js" in html
    assert "https://" not in html and "http://" not in html
    assert "https://" not in source and "http://" not in source
    assert "powerPreference: \"low-power\"" in source
    assert "MAX_FPS = 24" in source


def test_webengine_renderer_disables_remote_content_and_network_navigation():
    root = Path(__file__).resolve().parents[1]
    source = (root / "modules" / "core" / "luna_vrm_renderer.py").read_text(encoding="utf-8")
    assert '("LocalContentCanAccessRemoteUrls", False)' in source
    assert 'url.scheme() != "file"' in source
    assert 'Path(url.toLocalFile()).resolve() == self._index_file.resolve()' in source
    assert "MAX_MODEL_BYTES = 100 * 1024 * 1024" in source



def test_viewer_pins_the_complete_offline_vrm_runtime():
    root = Path(__file__).resolve().parents[1]
    package = json.loads(
        (root / "tools" / "luna-vrm-viewer" / "package.json").read_text(encoding="utf-8")
    )
    dependencies = package["dependencies"]
    assert dependencies["@pixiv/three-vrm"] == "3.6.1"
    assert dependencies["@pixiv/three-vrm-animation"] == "3.6.1"
    assert dependencies["three"] == "0.186.0"
    assert package["devDependencies"]["esbuild"] == "0.25.5"


def test_three_vrm_viewer_uses_layered_idle_motion_and_joint_safety():
    root = Path(__file__).resolve().parents[1]
    source = (root / "tools" / "luna-vrm-viewer" / "src" / "main.js").read_text(encoding="utf-8")
    assert "new IdleAnimationScheduler" in source
    assert "new JointLimits" in source
    assert "new PoseBlend" in source
    assert "createContextReactionClip" in source
    assert "suppressOutlierMeshes" in source
    assert "VRMUtils.deepDispose" in source
    assert "VRMUtils.rotateVRM0" in source
    assert "enableMicroMovement: false" in source


def test_renderer_forwards_webgl_and_model_errors_to_qt_fallback():
    root = Path(__file__).resolve().parents[1]
    python_source = (root / "modules" / "core" / "luna_vrm_renderer.py").read_text(encoding="utf-8")
    js_source = (root / "tools" / "luna-vrm-viewer" / "src" / "main.js").read_text(encoding="utf-8")
    assert "titleChanged.connect(self._on_page_title_changed)" in python_source
    assert "def _on_page_title_changed" in python_source
    assert "VEIO-LUNA-AVATAR:" in js_source


def test_viewer_normalizes_model_height_and_cleans_up_replaced_models():
    root = Path(__file__).resolve().parents[1]
    source = (root / "tools" / "luna-vrm-viewer" / "src" / "main.js").read_text(encoding="utf-8")
    assert "normalizeVrmScene(vrm, 1.6)" in source
    assert "targetHeight / bounds.size.y" in source
    assert "VRMUtils.deepDispose(currentVrm.scene)" in source



def test_incomplete_legacy_vrm_0_rig_is_rejected(tmp_path):
    source = _write_glb(tmp_path / "legacy-without-head.vrm", extension_name="VRM")
    document_bytes = source.read_bytes()
    chunk_length = struct.unpack("<I", document_bytes[12:16])[0]
    document = json.loads(document_bytes[20:20 + chunk_length].decode("utf-8"))
    document["extensions"]["VRM"]["humanoid"]["humanBones"] = [
        {"bone": "hips", "node": 0}
    ]
    chunk = json.dumps(document, separators=(",", ":")).encode("utf-8")
    chunk += b" " * ((-len(chunk)) % 4)
    source.write_bytes(
        struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(chunk))
        + struct.pack("<II", len(chunk), 0x4E4F534A)
        + chunk
    )
    with pytest.raises(AvatarModelError, match="hips وhead"):
        LunaAvatarModelStore.validate(source)



def test_unified_avatar_adapter_is_mounted_by_the_real_application():
    root = Path(__file__).resolve().parents[1]
    main_source = (root / "main.py").read_text(encoding="utf-8")
    display_source = (root / "modules" / "core" / "luna_avatar_display.py").read_text(encoding="utf-8")
    assert "from luna_avatar_display import LunaAvatarDisplay" in main_source
    assert "ev_avatar = LunaAvatarDisplay(BASE_DIR)" in main_source
    for method in (
        "def set_state", "def set_emotion", "def observe_user_text",
        "def react", "def set_viseme", "def set_attention_target",
        "def show_fallback", "def load_model_file",
    ):
        assert method in display_source


def test_avatar_display_preserves_behavior_when_3d_renderer_is_active():
    root = Path(__file__).resolve().parents[1]
    display_source = (root / "modules" / "core" / "luna_avatar_display.py").read_text(encoding="utf-8")
    qt_source = (root / "modules" / "core" / "lok_visual_avatar.py").read_text(encoding="utf-8")
    assert "self._fallback.set_external_rendering(True)" in display_source
    assert "self._fallback.behavior_frame" in display_source
    assert "self._behavior.step(dt)" in qt_source



def test_viewer_cleans_up_superseded_and_failed_model_loads():
    root = Path(__file__).resolve().parents[1]
    source = (root / "tools" / "luna-vrm-viewer" / "src" / "main.js").read_text(encoding="utf-8")
    assert "loadGeneration" in source
    assert "const isCurrentLoad = () => !disposed && loadGeneration === generation;" in source
    assert "if (!isCurrentLoad()) return;" in source
    assert "VRMUtils.deepDispose(gltf.scene)" in source
    assert "تعذر تجهيز نموذج LUNA:" in source



def test_vrm_bone_node_indices_must_reference_existing_glb_nodes(tmp_path):
    source = _write_glb(tmp_path / "broken-node-reference.vrm")
    document_bytes = source.read_bytes()
    chunk_length = struct.unpack("<I", document_bytes[12:16])[0]
    document = json.loads(document_bytes[20:20 + chunk_length].decode("utf-8"))
    document["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"]["head"]["node"] = 99
    chunk = json.dumps(document, separators=(",", ":")).encode("utf-8")
    chunk += b" " * ((-len(chunk)) % 4)
    source.write_bytes(
        struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(chunk))
        + struct.pack("<II", len(chunk), 0x4E4F534A)
        + chunk
    )
    with pytest.raises(AvatarModelError, match="مراجع عقد GLB صالحة"):
        LunaAvatarModelStore.validate(source)



def test_model_store_falls_back_to_per_user_app_data_when_install_folder_is_read_only(monkeypatch, tmp_path):
    import luna_vrm_renderer

    original_mkdir = Path.mkdir
    read_only_root = (tmp_path / "read-only-install" / "lok_data" / "avatar_models").resolve()
    user_data = tmp_path / "user-data"

    def reject_install_path(path, *args, **kwargs):
        if Path(path).resolve() == read_only_root:
            original_mkdir(path, *args, **kwargs)
            raise PermissionError("read-only install directory")
        return original_mkdir(path, *args, **kwargs)

    monkeypatch.setattr(luna_vrm_renderer, "_user_app_data_location", lambda: str(user_data))
    monkeypatch.setattr(Path, "mkdir", reject_install_path)

    store = LunaAvatarModelStore(tmp_path / "read-only-install")
    assert store.root == user_data / "lok_data" / "avatar_models"


def test_model_replacement_uses_revision_and_load_generation_tokens():
    root = Path(__file__).resolve().parents[1]
    python_source = (root / "modules" / "core" / "luna_vrm_renderer.py").read_text(encoding="utf-8")
    js_source = (root / "tools" / "luna-vrm-viewer" / "src" / "main.js").read_text(encoding="utf-8")
    assert "veio_revision=" in python_source
    assert "loadModel(" in python_source and "self._model_revision" in python_source
    assert "loadGeneration" in js_source
    assert "isCurrentLoad()" in js_source


def test_avatar_display_restores_user_cursor_follow_preference():
    root = Path(__file__).resolve().parents[1]
    source = (root / "modules" / "core" / "luna_avatar_display.py").read_text(encoding="utf-8")
    assert "self._saved_follow_cursor = self._fallback.follow_cursor" in source
    assert "self._fallback.set_follow_cursor(self._saved_follow_cursor)" in source



def test_windows_package_builds_and_collects_the_local_viewer_bundle():
    root = Path(__file__).resolve().parents[1]
    package = json.loads(
        (root / "tools" / "luna-vrm-viewer" / "package.json").read_text(encoding="utf-8")
    )
    spec = (root / "VEIO.spec").read_text(encoding="utf-8")
    workflow = (root / ".github" / "workflows" / "windows-build.yml").read_text(encoding="utf-8")
    assert "--target=chrome100" in package["scripts"]["build"]
    assert 'ASSETS_DIR.rglob("*")' in spec
    assert "assets/luna_avatar/viewer.bundle.js" in workflow
    assert "npm run build" in workflow



def test_viewer_deduplicates_vrm_blink_and_look_at_expression_channels():
    root = Path(__file__).resolve().parents[1]
    source = (root / "tools" / "luna-vrm-viewer" / "src" / "main.js").read_text(encoding="utf-8")
    assert "hasCombinedBlink" in source
    assert 'name === "blinkLeft" || name === "blinkRight"' in source
    assert "hasVrmLookAt" in source
    assert 'name.startsWith("eyeLook")' in source


def test_viewer_uses_luna_shoulder_sway_channel():
    root = Path(__file__).resolve().parents[1]
    source = (root / "tools" / "luna-vrm-viewer" / "src" / "main.js").read_text(encoding="utf-8")
    behavior = (root / "modules" / "core" / "luna_avatar_behavior.py").read_text(encoding="utf-8")
    assert "body.shoulder_sway" in source
    assert '"shoulder_sway"' in behavior
    assert "leftShoulderNode" in source and "rightShoulderNode" in source



def test_context_reactions_do_not_pause_the_idle_breathing_layer():
    root = Path(__file__).resolve().parents[1]
    source = (root / "tools" / "luna-vrm-viewer" / "src" / "main.js").read_text(encoding="utf-8")
    idle = (root / "tools" / "luna-vrm-viewer" / "src" / "aiembodied" / "animations" / "idle-scheduler.ts").read_text(encoding="utf-8")
    assert "idleScheduler.suspend" not in source
    assert "idleScheduler?.update(delta)" in source
    assert "this.startClip(handle)" in idle


def test_renderable_bounds_skip_meshes_hidden_as_outliers():
    root = Path(__file__).resolve().parents[1]
    source = (root / "tools" / "luna-vrm-viewer" / "src" / "main.js").read_text(encoding="utf-8")
    assert "|| !object.visible) return;" in source



def test_remove_model_unloads_vrm_and_invalidates_pending_renderer_loads():
    root = Path(__file__).resolve().parents[1]
    python_source = (root / "modules" / "core" / "luna_vrm_renderer.py").read_text(encoding="utf-8")
    display_source = (root / "modules" / "core" / "luna_avatar_display.py").read_text(encoding="utf-8")
    js_source = (root / "tools" / "luna-vrm-viewer" / "src" / "main.js").read_text(encoding="utf-8")
    assert "def clear_model(self)" in python_source
    assert "self._renderer.clear_model()" in display_source
    assert "function clearModel()" in js_source
    assert "loadGeneration += 1" in js_source
    assert "VRMUtils.deepDispose(currentVrm.scene)" in js_source


def test_vrm0_orientation_utility_is_not_applied_to_vrm1_models():
    root = Path(__file__).resolve().parents[1]
    source = (root / "tools" / "luna-vrm-viewer" / "src" / "main.js").read_text(encoding="utf-8")
    assert 'if (vrm.meta?.metaVersion === "0") VRMUtils.rotateVRM0?.(vrm);' in source



def test_low_memory_fallback_unloads_model_but_keeps_saved_model_restore():
    root = Path(__file__).resolve().parents[1]
    display = (root / "modules" / "core" / "luna_avatar_display.py").read_text(encoding="utf-8")
    visual = (root / "modules" / "core" / "lok_visual_avatar.py").read_text(encoding="utf-8")
    assert "self._renderer.clear_model()" in display
    assert "def load_saved_model(self)" in display
    assert "self._fallback.set_saved_model_available(True)" in display
    assert "self._fallback.set_saved_model_available(False)" in display
    assert "عرض آخر شخصية LUNA محفوظة" in visual



def test_legacy_vrm0_license_metadata_is_preserved(tmp_path):
    source = _write_glb(tmp_path / "legacy-license.vrm", extension_name="VRM")
    info = LunaAvatarModelStore.validate(source)
    assert info.spec_version == "0.x"
    assert info.license_name == "Test License"
    assert info.license_url == "https://example.invalid/license"
    assert info.other_license_url == "https://example.invalid/other"
    assert info.copyright_information == "Test copyright notice"


def _vrm1_expression(index: int, *, node: int = 2, weight: float = 1.0) -> dict:
    return {"morphTargetBinds": [{"node": node, "index": index, "weight": weight}]}


def _vrm0_expression(index: int, *, mesh: int = 0, weight: float = 100.0) -> dict:
    return {"binds": [{"mesh": mesh, "index": index, "weight": weight}]}


def test_vrm1_reports_bound_visemes_blink_gaze_and_emotions(tmp_path):
    names = {
        "aa", "ih", "ou", "ee", "oh",
        "blink", "blinkLeft", "blinkRight",
        "lookUp", "lookDown", "lookLeft", "lookRight",
        "happy", "angry", "sad", "relaxed", "surprised",
    }
    expressions = {
        "preset": {
            name: _vrm1_expression(index)
            for index, name in enumerate(sorted(names))
        },
        "custom": {"smirkLeft": _vrm1_expression(20)},
    }
    source = _write_glb(
        tmp_path / "LUNA-full-face.vrm",
        facial_data={"expressions": expressions, "lookAt": {"type": "bone"}},
        morph_target_count=21,
    )

    info = LunaAvatarModelStore.validate(source)
    report = info.facial_controls

    assert report["schema"] == "VRM 1.0"
    assert report["morph_target_count"] == 21
    assert report["lip_sync_complete"] is True
    assert report["blink_available"] is True
    assert report["groups"]["gaze"]["complete"] is True
    assert report["groups"]["emotion"]["complete"] is True
    assert report["look_at_mode"] == "bone"
    assert report["custom_expression_count"] == 1
    assert report["has_basic_face_controls"] is True
    assert report["warnings"][-1].startswith("وجود Morph Target")
    assert info.to_dict()["facial_controls"] == report


def test_vrm1_reports_declared_but_unbound_and_missing_presets_without_rejecting_import(tmp_path):
    source = _write_glb(
        tmp_path / "LUNA-partial-face.vrm",
        facial_data={
            "expressions": {
                "preset": {
                    "aa": _vrm1_expression(0),
                    "ih": _vrm1_expression(1, node=99),
                    "blink": _vrm1_expression(99),
                }
            }
        },
        morph_target_count=1,
    )

    info = LunaAvatarModelStore.validate(source)
    report = info.facial_controls

    assert report["lip_sync_complete"] is False
    assert report["groups"]["lip_sync"]["available"] == ["aa"]
    assert report["groups"]["lip_sync"]["declared_but_unbound"] == ["ih"]
    assert report["groups"]["lip_sync"]["missing"] == ["ih", "ou", "ee", "oh"]
    assert report["groups"]["blink"]["available"] == []
    assert report["look_at_mode"] == "none"
    assert any("أشكال فم ناقصة" in warning for warning in report["warnings"])


def test_vrm0_maps_legacy_aieou_blink_gaze_and_emotion_presets(tmp_path):
    legacy_groups = []
    entries = [
        ("A", 0), ("I", 1), ("U", 2), ("E", 3), ("O", 4),
        ("Blink", 5), ("Blink_L", 6), ("Blink_R", 7),
        ("LookUp", 8), ("LookDown", 9), ("LookLeft", 10), ("LookRight", 11),
        ("Joy", 12), ("Angry", 13), ("Sorrow", 14), ("Fun", 15),
        ("MyCustomFace", 16),
    ]
    for preset_name, index in entries:
        legacy_groups.append({
            "presetName": preset_name,
            **_vrm0_expression(index),
        })
    source = _write_glb(
        tmp_path / "LUNA-legacy-full.vrm",
        extension_name="VRM",
        facial_data={"blendShapeMaster": {"blendShapeGroups": legacy_groups}},
        morph_target_count=17,
    )

    report = LunaAvatarModelStore.validate(source).facial_controls
    assert report["schema"] == "VRM 0.x"
    assert report["lip_sync_complete"] is True
    assert report["groups"]["lip_sync"]["available"] == ["aa", "ih", "ou", "ee", "oh"]
    assert report["blink_available"] is True
    assert report["groups"]["gaze"]["complete"] is True
    assert report["groups"]["emotion"]["complete"] is True
    assert report["custom_expression_count"] == 1


def test_facial_report_does_not_count_zero_weight_or_out_of_range_morphs(tmp_path):
    source = _write_glb(
        tmp_path / "LUNA-invalid-facial-binds.vrm",
        facial_data={
            "expressions": {
                "preset": {
                    "aa": _vrm1_expression(0, weight=0),
                    "ih": _vrm1_expression(10),
                }
            }
        },
        morph_target_count=1,
    )

    report = LunaAvatarModelStore.validate(source).facial_controls
    assert report["groups"]["lip_sync"]["available"] == []
    assert set(report["groups"]["lip_sync"]["declared_but_unbound"]) == {"aa", "ih"}
    assert report["has_basic_face_controls"] is False


def test_vrm_without_facial_expressions_remains_importable_with_clear_warnings(tmp_path):
    source = _write_glb(tmp_path / "LUNA-no-face.vrm", morph_target_count=0)
    info = LunaAvatarModelStore.validate(source)

    assert info.spec_version == "1.0"
    assert info.facial_controls["lip_sync_complete"] is False
    assert info.facial_controls["blink_available"] is False
    assert info.facial_controls["has_basic_face_controls"] is False
    assert len(info.facial_controls["warnings"]) >= 3
