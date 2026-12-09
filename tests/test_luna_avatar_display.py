"""Integration contracts for the shared TalkingHead / VRM / Qt avatar surface."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"


def test_all_three_renderers_share_one_behavior_controller():
    display = (CORE / "luna_avatar_display.py").read_text(encoding="utf-8")
    host = (CORE / "luna_avatar_host.py").read_text(encoding="utf-8")
    assert "self._fallback = VisualAvatar()" in display
    assert "LunaAvatarHost(self, controller=self._fallback)" in display
    assert "LunaVrmRenderer" in display
    assert "self._renderer.set_frame(self._fallback.behavior_frame)" in display
    assert "def show_talkinghead" in display
    assert "def show_fallback" in display
    assert "def set_active" in host


def test_talkinghead_mode_and_webengine_fallback_resize_the_same_surface():
    display = (CORE / "luna_avatar_display.py").read_text(encoding="utf-8")
    host = (CORE / "luna_avatar_host.py").read_text(encoding="utf-8")
    assert "rendererModeChanged.connect(self._on_talkinghead_mode_changed)" in display
    assert 'if mode in {"3d", "3d-loading"}' in display
    assert "rendererModeChanged.emit(self.renderer_mode)" in host
    assert '"avatar3d" / "dist" / "index.html"' in host


def test_main_keeps_the_vrm_store_and_defaults_new_sessions_to_the_glb_avatar():
    main = (ROOT / "main.py").read_text(encoding="utf-8")
    display = (CORE / "luna_avatar_display.py").read_text(encoding="utf-8")
    spec = (ROOT / "VEIO.spec").read_text(encoding="utf-8")
    assert "ev_avatar = LunaAvatarDisplay(BASE_DIR)" in main
    assert "LunaAvatarModelStore" in display
    assert "self.show_talkinghead()" in display
    assert "self._store.current_model()" in display
    assert "def observe_avatar_text" in display
    assert "avatar3d_datas" in spec and "*avatar3d_datas" in spec
    assert "avatar_facs_datas" in spec and "*avatar_facs_datas" in spec


def test_failed_hidden_talkinghead_does_not_pause_vrm_behavior():
    host = (CORE / "luna_avatar_host.py").read_text(encoding="utf-8")
    block = host.split("def _use_qt_fallback", 1)[1].split("def _sync_frame_to_web", 1)[0]
    assert "was_active = self._active" in block
    assert "if was_active:" in block
    assert "self._controller.set_external_renderer_active(False)" in block


def test_failed_vrm_import_restores_the_default_glb_mode():
    display = (CORE / "luna_avatar_display.py").read_text(encoding="utf-8")
    error_block = display.split("except (AvatarModelError, RuntimeError, OSError) as error:", 1)[1]
    assert "self.show_talkinghead()" in error_block



def test_companion_scale_changes_only_the_floating_surface_size():
    display = (CORE / "luna_avatar_display.py").read_text(encoding="utf-8")
    companion = (CORE / "luna_avatar_companion.py").read_text(encoding="utf-8")
    assert "self._companion_scale = 1.0" in display
    assert "scale = max(0.40, min(1.50, float(self._companion_scale)))" in display
    assert "setter(self._avatar_scale)" in companion
    assert "setter(1.0)" in companion
    assert "self._set_renderer_size(276, 360)" in display
    assert "self._set_renderer_size(120, 140)" in display



def test_screen_attention_api_uses_explicit_screen_coordinates_and_regions():
    display = (CORE / "luna_avatar_display.py").read_text(encoding="utf-8")
    host = (CORE / "luna_avatar_host.py").read_text(encoding="utf-8")
    main = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "def look_at_screen_point(" in display
    assert "def focus_screen_region(" in display
    assert "head.lookAt(px, py, ms)" in host
    assert "def _luna_focus_screen_pointer(" in main
    helper = main.split("def _luna_focus_screen_pointer(", 1)[1].split("def _launch_screen_explain(", 1)[0]
    assert "privacy_mode') == 'private'" in helper
    assert "gates.get('screen_view', False)" in helper
    assert "QCursor.pos()" in helper
    assert "_luna_focus_screen_pointer(require_explicit_cloud_permission=True)" in main
    assert "_luna_focus_screen_pointer(require_explicit_cloud_permission=False)" in main



def test_avatar_menu_routes_gestures_to_the_active_renderer_and_guards_3d_only_actions():
    display = (CORE / "luna_avatar_display.py").read_text(encoding="utf-8")
    block = display.split("def play_scene_gesture(", 1)[1].split("def showEvent(", 1)[0]
    assert "self._talkinghead.play_scene_gesture(selected)" in block
    assert "self._fallback.play_gesture(selected)" in block
    menu = display.split("def _show_avatar_menu(", 1)[1].split("def contextMenuEvent(", 1)[0]
    assert "self.play_scene_gesture(selected)" in menu
    assert 'self._talkinghead.renderer_mode == "3d"' in menu
    assert "props_menu.setEnabled" in menu
    assert "looks_menu.setEnabled" in menu



def test_screen_gaze_is_temporary_and_does_not_leave_manual_attention_stuck():
    display = (CORE / "luna_avatar_display.py").read_text(encoding="utf-8")
    host = (CORE / "luna_avatar_host.py").read_text(encoding="utf-8")
    bridge = (ROOT / "modules" / "avatar3d" / "src" / "behavior-bridge.js").read_text(encoding="utf-8")
    page = (ROOT / "modules" / "avatar3d" / "src" / "main.js").read_text(encoding="utf-8")
    assert "self._screen_focus_generation += 1" in display
    assert "QTimer.singleShot(duration, lambda token=generation: self._clear_screen_focus(token))" in display
    assert "self._fallback.set_attention_target(None, 0.0)" in display
    assert "head.lookAt(x, y, ms)" in host
    assert "skipGaze: Date.now() < screenFocusUntil" in page
    assert "if (skipGaze && morph.startsWith(\"eyeLook\"))" in bridge
    assert 'if (previouslyActive.has(morph)) head.setValue(morph, 0, 0)' in bridge
