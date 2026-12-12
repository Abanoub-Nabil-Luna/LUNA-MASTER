"""Contract checks for vendored TalkingHead and MotionEngine integration."""
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AVATAR = ROOT / "modules" / "avatar3d"
TALKING_HEAD = AVATAR / "vendor" / "talkinghead"
MOTION_ENGINE = AVATAR / "vendor" / "motion-engine"


def test_local_avatar_runtime_uses_pinned_upstream_versions():
    package = json.loads((AVATAR / "package.json").read_text(encoding="utf-8"))
    talking = json.loads((TALKING_HEAD / "package.json").read_text(encoding="utf-8"))
    assert package["dependencies"]["three"] == "0.180.0"
    assert package["devDependencies"]["talkinghead"] == "file:vendor/talkinghead"
    assert package["scripts"]["build"].startswith("node scripts/prepare-luna-model.mjs && vite build")
    assert talking["version"] == "1.6.0"
    assert talking["upstreamTag"] == "v1.7.0"
    assert package["devDependencies"]["vitest"] == "5.0.5"


def test_upstream_renderer_and_expression_engine_sources_are_vendored_with_licenses():
    assert (TALKING_HEAD / "modules" / "talkinghead.mjs").is_file()
    assert (TALKING_HEAD / "modules" / "dynamicbones.mjs").is_file()
    assert (TALKING_HEAD / "modules" / "playback-worklet.js").is_file()
    assert (TALKING_HEAD / "README.md").is_file()
    assert (TALKING_HEAD / "LICENSE").is_file()
    assert (MOTION_ENGINE / "src" / "index.js").is_file()
    assert (MOTION_ENGINE / "src" / "adapter.js").is_file()
    assert (MOTION_ENGINE / "src" / "face.js").is_file()
    assert (MOTION_ENGINE / "src" / "body.js").is_file()
    assert (MOTION_ENGINE / "src" / "facs.json").is_file()
    assert (MOTION_ENGINE / "src" / "gestures.json").is_file()
    assert (MOTION_ENGINE / "LICENSE").is_file()
    assert (MOTION_ENGINE / "README.md").is_file()
    assert (MOTION_ENGINE / "types" / "index.d.ts").is_file()
    assert (MOTION_ENGINE / "types" / "body.d.ts").is_file()


def test_full_body_glb_contract_and_local_only_model_loading():
    source = (AVATAR / "src" / "main.js").read_text(encoding="utf-8")
    html = (AVATAR / "index.html").read_text(encoding="utf-8")
    assert 'from "../vendor/talkinghead/modules/talkinghead.mjs"' in source
    assert 'from "../vendor/motion-engine/src/index.js"' in source
    assert "new TalkingHead(mount" in source
    assert "await head.showAvatar" in source
    assert 'body: "F"' in source
    assert "new MotionEngine(head," in source
    assert ".glb" in html
    talking_source = (TALKING_HEAD / "modules" / "talkinghead.mjs").read_text(encoding="utf-8")
    assert "lipsyncModuleLoaders" in talking_source
    assert "const workletUrl = new URL(\'./playback-worklet.js\', import.meta.url);" in talking_source
    assert "audioWorklet.addModule(workletUrl.href)" in talking_source
    assert talking_source.count("const workletUrl") == 1
    assert "import(moduleName)" not in talking_source
    assert ".vrm" not in html
    assert "URL.createObjectURL(file)" in source
    assert "https://" not in source
    assert "dracoEnabled: false" in source


def test_motion_engine_direct_channels_replace_the_parallel_custom_renderer():
    source = (AVATAR / "src" / "main.js").read_text(encoding="utf-8")
    assert "motion.director.apply(decision.answers, speaker)" in source
    assert "motion.director.scheduleRelax()" in source
    assert "motion.face.play(name)" not in source
    assert "motion.body.play(resolved)" not in source
    assert "head.setValue(morph, value, 0)" in source
    assert "new MotionEngine(head," in source
    assert "class LunaAvatarBehaviorEngine" not in source
    assert "createProceduralPreview" not in source


def test_qt_host_bridges_local_user_and_avatar_decisions_to_talkinghead():
    host = (ROOT / "modules" / "core" / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    visual = (ROOT / "modules" / "core" / "core_vision" / "lok_visual_avatar.py").read_text(encoding="utf-8")
    main = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "window.VEIOAvatar && window.VEIOAvatar.applyState(" in host
    assert '"decision": self._controller.last_motion_decision' in host
    assert '"decision_id": self._controller.last_motion_decision_sequence' in host
    assert "def observe_user_text" in host
    assert "def observe_avatar_text" in host
    assert "self._behavior.set_gesture(name)" in visual
    display = (ROOT / "modules" / "core" / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    assert "LunaAvatarHost(self, controller=self._fallback)" in display
    assert "ev_avatar = LunaAvatarDisplay(BASE_DIR)" in main


def test_motionengine_upstream_contract_suite_is_present():
    test_dir = MOTION_ENGINE / "test"
    expected = {
        "adapter.test.js", "body.test.js", "director.test.js", "face.test.js",
        "facs.test.js", "index.test.js", "segmenter.test.js", "systemone.test.js",
    }
    assert expected.issubset({path.name for path in test_dir.glob("*.test.js")})


def test_offline_bundle_remains_single_file_and_csp_restricted():
    build_script = (AVATAR / "scripts" / "inline-assets.mjs").read_text(encoding="utf-8")
    html = (AVATAR / "index.html").read_text(encoding="utf-8")
    host = (ROOT / "modules" / "core" / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    assert 'createHash("sha256")' in build_script
    assert "script-src 'self' 'sha256-" in build_script
    assert "worker-src 'self' blob: data:" in html
    assert "LocalContentCanAccessRemoteUrls, False" in host
    assert "LocalContentCanAccessFileUrls, False" in host



def test_talkinghead_vendor_matches_the_motion_engine_tested_api_version():
    package = json.loads((TALKING_HEAD / "package.json").read_text(encoding="utf-8"))
    source = (TALKING_HEAD / "modules" / "talkinghead.mjs").read_text(encoding="utf-8")
    assert package["upstreamTag"] == "v1.7.0"
    assert "import { DynamicBones } from './dynamicbones.mjs';" in source or "import{ DynamicBones } from './dynamicbones.mjs';" in source
    assert "import './retargeter.mjs'" not in source
    assert source.count("const workletUrl") == 1
    assert "playbackWorkletSource" not in source



def test_all_talkinghead_blender_preparation_tools_are_transferred():
    tools = ROOT / "modules" / "avatar3d" / "tools" / "blender"
    expected = {
        "build-extras-from-arkit.py",
        "build-visemes-from-arkit.py",
        "rename-avatarsdk-shapekeys.py",
        "rename-cc4-shapekeys.py",
        "rename-mixamo-bones.py",
        "rename-rocketbox-shapekeys.py",
        "rename-tomcat-shapekeys.py",
        "README.md",
    }
    assert expected.issubset({path.name for path in tools.iterdir()})


def test_motionengine_calibration_lab_is_complete_and_local_only():
    lab = MOTION_ENGINE / "lab"
    expected = {
        "README.md", "index.html", "face.js", "body.html", "body.js",
        "lab.css", "measure.js", "sheet.js", "stage.js", "vite.config.js",
    }
    assert expected.issubset({path.name for path in lab.iterdir()})
    models = lab / "models" / "README.md"
    assert models.is_file()
    stage = (lab / "stage.js").read_text(encoding="utf-8")
    config = (lab / "vite.config.js").read_text(encoding="utf-8")
    assert "dracoEnabled: false" in stage
    assert "./LUNA.glb" in stage
    assert "https://" not in stage
    assert "127.0.0.1" in config
    assert "demo/public" not in config


def test_avatar_toolchain_has_local_scripts_and_the_upstream_manifest():
    package = json.loads((AVATAR / "package.json").read_text(encoding="utf-8"))
    manifest = json.loads((AVATAR / "vendor" / "UPSTREAM_MANIFEST.json").read_text(encoding="utf-8"))
    assert package["engines"]["node"] == ">=22"
    assert package["scripts"]["lab:motion"].startswith("node scripts/prepare-luna-model.mjs && vite --config")
    assert package["scripts"]["prepare:model"] == "node scripts/prepare-luna-model.mjs"
    assert package["scripts"]["lint:motion"].startswith("eslint")
    assert package["scripts"]["format:check:motion"].startswith("prettier")
    assert package["devDependencies"]["talkinghead"] == "file:vendor/talkinghead"
    assert manifest["talkinghead"]["tag"] == "v1.7.0"
    assert manifest["motion_engine"]["tag"] == "v2.3.2"
    imported = manifest["talkinghead"]["files"] + manifest["motion_engine"]["files"]
    assert all(item["local_blob_sha"] for item in imported)
    assert all(item["status"] in {"identical", "adapted"} for item in imported)
    assert not any(path.suffix.lower() in {".glb", ".fbx"} for path in (AVATAR / "vendor").rglob("*") if path.is_file())


def test_3d_renderer_consumes_natural_eye_behavior_from_the_local_frame():
    bridge = (AVATAR / "src" / "behavior-bridge.js").read_text(encoding="utf-8")
    bridge_tests = (AVATAR / "src" / "behavior-bridge.test.js").read_text(encoding="utf-8")
    main = (AVATAR / "src" / "main.js").read_text(encoding="utf-8")

    assert "applyBehaviorEyeFrame(head, frame, activeBehaviorEyeMorphs)" in main
    assert "eyeBlinkLeft" in bridge and "eyeBlinkRight" in bridge
    assert "eyeLookInLeft" in bridge and "eyeLookOutRight" in bridge
    assert "previouslyActive.has(morph)" in bridge
    assert "resets a previously active eye morph" in bridge_tests

def test_3d_avatar_loads_a_pinned_local_model_by_default():
    avatar_main = (AVATAR / "src" / "main.js").read_text(encoding="utf-8")
    model_preparer = (AVATAR / "scripts" / "prepare-luna-model.mjs").read_text(encoding="utf-8")
    assert 'import lunaModelUrl from "../assets/LUNA.glb?url";' in avatar_main
    assert 'void loadModelUrl(lunaModelUrl, "LUNA.glb");' in avatar_main
    assert "SOURCE_GIT_BLOB_SHA1" in model_preparer
    assert "LeftEye" in model_preparer and "RightEye" in model_preparer
    assert "MAX_INLINE_MODEL_BYTES" in model_preparer

def test_webengine_waits_for_completed_glb_load_before_activating_3d():
    host = (ROOT / "modules" / "core" / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    main = (AVATAR / "src" / "main.js").read_text(encoding="utf-8")

    assert "self._model_status_timer.setInterval(500)" in host
    assert "self._model_status_timer.start()" in host
    assert "self._poll_web_status()" in host
    assert 'status.get("loaded") is True' in host
    assert 'status.get("modelError")' in host
    assert "self._model_status_attempts >= 240" in host
    assert "modelReady = true" in main
    assert "modelLoading = true" in main
    assert "loading: modelLoading" in main
    assert "modelLoadError = String(error?.message" in main
    assert "loaded: modelReady" in main


def test_model_failure_and_webgl_failure_return_to_the_qt_fallback():
    host = (ROOT / "modules" / "core" / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    block = host.split("def _on_web_capability_checked", 1)[1].split("def _use_qt_fallback", 1)[0]
    assert 'status.get("webgl") is False' in block
    assert 'status.get("modelError")' in block
    assert "self._use_qt_fallback()" in block

    fallback = host.split("def _use_qt_fallback", 1)[1].split("def _sync_frame_to_web", 1)[0]
    assert "status_timer.stop()" in fallback
    assert "self._stack.setCurrentWidget(self._controller)" in fallback

def test_host_keeps_monitoring_replacement_models_and_removes_duplicate_picker_methods():
    host = (ROOT / "modules" / "core" / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    assert host.count("def open_model_picker(self)") == 1
    assert host.count("def reset_model_view(self)") == 1
    ready = host.split("def _on_web_capability_checked", 1)[1].split("def _use_qt_fallback", 1)[0]
    assert 'if status.get("webgl") is False or status.get("modelError")' in ready
    assert "if self._web_ready:" in ready
    assert "return" in ready
    loaded_branch = ready.split('if status.get("webgl") is True and status.get("loaded") is True:', 1)[1]
    assert "self._model_status_timer.stop()" not in loaded_branch

def test_threejs_license_matches_the_pinned_runtime_dependency():
    package = json.loads((AVATAR / "package.json").read_text(encoding="utf-8"))
    license_text = (ROOT / "THIRD_PARTY_LICENSES" / "three-js-MIT.txt").read_text(encoding="utf-8")
    version = package["dependencies"]["three"]
    assert version == "0.180.0"
    assert "tree/r180" in license_text
    assert f"Package: three {version}" in license_text
    assert "Package: three 0.186.0" not in license_text


def test_talkinghead_model_host_waits_for_an_actual_model_not_only_webgl():
    host = (ROOT / "modules" / "core" / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    main = (AVATAR / "src" / "main.js").read_text(encoding="utf-8")
    assert "window.VEIOAvatar.getStatus()" in host
    assert 'status.get("loaded") is True' in host
    assert 'status.get("modelError")' in host
    assert "modelLoading = true" in main
    assert "loading: modelLoading" in main

def test_late_model_ready_callback_does_not_reactivate_talkinghead_after_qt_fallback():
    host = (ROOT / "modules" / "core" / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    block = host.split("if status.get(\"webgl\") is True and status.get(\"loaded\") is True:", 1)[1]
    inactive = block.split("self.renderer_mode = \"3d\"", 1)[0]
    assert "if not self._active:" in inactive
    assert "self.renderer_mode = \"2d\"" in inactive
    assert "return" in inactive
    assert "self._web_ready = True" in inactive



def test_host_maps_only_an_explicit_screen_target_into_talkinghead_look_at():
    host = (ROOT / "modules" / "core" / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    avatar_main = (AVATAR / "src" / "main.js").read_text(encoding="utf-8")
    assert "def look_at_screen_point(" in host
    assert "self._view.mapFromGlobal(QPoint(int(global_x), int(global_y)))" in host
    assert "window.VEIOAvatar && window.VEIOAvatar.lookAtScreen(" in host
    assert "function lookAtScreen(x, y, duration = 850)" in avatar_main
    assert "head.lookAt(px, py, ms)" in avatar_main
    assert "screenFocusUntil = Date.now() + getLunaScreenFocusLockDurationMs(ms)" in avatar_main
    assert "{ skipGaze: Date.now() < screenFocusUntil }" in avatar_main



def test_talkinghead_host_exposes_all_virtual_props_transfer_and_side_panels():
    host = (ROOT / "modules" / "core" / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    web = (AVATAR / "src" / "main.js").read_text(encoding="utf-8")
    for prop in ("phone", "tablet", "cup", "stylus", "laser", "card"):
        assert f'"{prop}"' in host
    assert "def transfer_virtual_prop(" in host
    assert "window.VEIOAvatar && window.VEIOAvatar.transferVirtualProp(" in host
    assert "def notify_side_panel(" in host
    assert "window.VEIOAvatar && window.VEIOAvatar.notifySidePanel(" in host
    assert "def clear_side_notifications(" in host
    assert "window.VEIOAvatar && window.VEIOAvatar.clearSideNotifications();" in host
    assert "self.avatarScriptRequested.emit(str(script))" in host
    assert "self.avatarScriptRequested.connect(self._run_avatar_script)" in host
    assert "window.VEIOAvatar && window.VEIOAvatar.getVirtualPropStatus();" in host
    assert "getVirtualPropStatus()" in web


def test_talkinghead_host_bounds_notification_payload_and_rejects_invalid_prop_hand():
    host = (ROOT / "modules" / "core" / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    assert 'if prop_id not in {"phone", "tablet", "cup", "stylus", "laser", "card"}' in host
    assert 'if hand_id not in {"left", "right"}' in host
    assert 'if selected not in {None, "left", "right"}' in host
    assert 'if selected_tone not in tones' in host
    assert 'lifetime > 120_000' in host
    assert '[:48]' in host and '[:180]' in host
