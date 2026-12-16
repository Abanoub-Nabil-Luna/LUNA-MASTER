"""Integration contracts for the shared TalkingHead / VRM / Qt avatar surface."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"


def test_all_three_renderers_share_one_behavior_controller():
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    host = (CORE / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    assert "self._fallback = VisualAvatar()" in display
    assert "LunaAvatarHost(self, controller=self._fallback)" in display
    assert "LunaVrmRenderer" in display
    assert "self._renderer.set_frame(self._fallback.behavior_frame)" in display
    assert "def show_talkinghead" in display
    assert "def show_fallback" in display
    assert "def set_active" in host


def test_talkinghead_mode_and_webengine_fallback_resize_the_same_surface():
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    host = (CORE / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    assert "rendererModeChanged.connect(self._on_talkinghead_mode_changed)" in display
    assert 'if mode in {"3d", "3d-loading"}' in display
    assert "rendererModeChanged.emit(self.renderer_mode)" in host
    assert '"avatar3d" / "dist" / "index.html"' in host


def test_main_keeps_the_vrm_store_and_defaults_new_sessions_to_the_glb_avatar():
    main = (ROOT / "main.py").read_text(encoding="utf-8")
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    spec = (ROOT / "VEIO.spec").read_text(encoding="utf-8")
    assert "ev_avatar = LunaAvatarDisplay(BASE_DIR)" in main
    assert "LunaAvatarModelStore" in display
    assert "self.show_talkinghead()" in display
    assert "self._store.current_model()" in display
    assert "def observe_avatar_text" in display
    assert "avatar3d_datas" in spec and "*avatar3d_datas" in spec
    assert "avatar_facs_datas" in spec and "*avatar_facs_datas" in spec


def test_failed_hidden_talkinghead_does_not_pause_vrm_behavior():
    host = (CORE / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    block = host.split("def _use_qt_fallback", 1)[1].split("def _sync_frame_to_web", 1)[0]
    assert "was_active = self._active" in block
    assert "if was_active:" in block
    assert "self._controller.set_external_renderer_active(False)" in block


def test_failed_vrm_import_restores_the_default_glb_mode():
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    error_block = display.split("except (AvatarModelError, RuntimeError, OSError) as error:", 1)[1]
    assert "self.show_talkinghead()" in error_block



def test_screen_gaze_uses_the_shared_controller_and_expires_back_to_natural_gaze():
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    host = (CORE / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    assert "def look_at_screen_point(" in display
    assert "def focus_screen_region(" in display
    assert "self._fallback.set_attention_target(x, y)" in display
    assert "self._gaze_policy.set_task_point(" in display
    assert "self._gaze_policy.set_element(" in display
    assert "self._sync_gaze_policy()" in display
    assert "self._talkinghead.look_at_screen_point(" in display
    assert "self._view.mapFromGlobal(QPoint" in host
    assert "window.VEIOAvatar && window.VEIOAvatar.lookAtScreen(" in host


def test_speech_prosody_is_forwarded_to_the_same_shared_behavior_controller():
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    visual = (CORE / "core_vision" / "lok_visual_avatar.py").read_text(encoding="utf-8")
    assert "def set_speech_prosody(" in display
    assert "self._fallback.set_speech_prosody(pace, energy, emphasis, pause)" in display
    assert "def _drive_qt_speech_emphasis(" in visual
    assert "if not self._external_rendering:" in visual

def test_policy_drives_screen_element_and_semantic_gaze_for_shared_renderers():
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    host = (CORE / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    assert "self._gaze_policy = GazePolicy()" in display
    assert "self._gaze_policy.resolve(now_ms=self._gaze_now_ms())" in display
    assert "def set_semantic_gaze(" in display
    assert "def set_cursor_gaze(" in display
    assert "self._talkinghead.set_attention_target(x, y" in display
    assert "self._fallback.set_attention_target(x, y)" in display
    assert "def set_attention_target(self, x: float, y: float" in host


def test_performance_profile_reaches_qt_vrm_and_talkinghead_update_cadence():
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    visual = (CORE / "core_vision" / "lok_visual_avatar.py").read_text(encoding="utf-8")
    host = (CORE / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    assert "def apply_performance_profile(" in display
    assert "self._fallback.set_performance_budget(" in display
    assert "effects_level=profile.effects_level" in display
    assert "idle_motion=profile.idle_motion" in display
    assert "viseme_smoothing_ms=profile.viseme_smoothing_ms" in display
    assert "self._sync_timer.setInterval(frame_interval_ms)" in display
    assert "self._talkinghead.set_performance_budget(frame_interval_ms)" in display
    assert "def set_performance_budget(" in visual
    assert "def set_performance_budget(" in host
    assert "self._behavior_tick_ms" in visual
    assert "self._behavior.set_performance_budget(" in visual


def test_live_cursor_tracking_feeds_low_priority_gaze_without_overriding_manual_focus():
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    assert "self._cursor_gaze_timer.setInterval(140)" in display
    assert "def _track_cursor_gaze(" in display
    assert "self._gaze_policy.set_cursor(" in display
    assert "if self._legacy_attention_active:" in display
    assert "if not self.isVisible() or not self._fallback.follow_cursor:" in display



def test_avatar_picker_routes_vrm_and_glb_through_one_local_selection_flow():
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    host = (CORE / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    web = (ROOT / "modules" / "avatar3d" / "src" / "main.js").read_text(encoding="utf-8")
    assert "Avatar models (*.vrm *.glb)" in display
    assert "def load_avatar_file(" in display
    assert 'if extension == ".vrm":' in display
    assert 'if extension == ".glb":' in display
    assert "def load_talkinghead_model_file(" in display
    assert 'self._settings.setValue("avatar/active_model_kind", "glb")' in display
    assert "def load_model_file(self, file_path: str | Path) -> bool:" in host
    assert "base64.b64encode(raw)" in host
    assert "window.VEIOAvatar.loadModelBase64(" in host
    assert "loadModelBase64," in web


def test_avatar_selection_restores_last_local_model_and_default_can_clear_it():
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    assert 'self._settings.value("avatar/active_model_kind", default_kind)' in display
    assert 'self._settings.setValue("avatar/active_model_kind", "vrm")' in display
    assert 'self._settings.setValue("avatar/active_model_kind", "default")' in display
    assert 'self._settings.remove("avatar/custom_glb_path")' in display



def test_glb_picker_fails_safely_without_webengine_and_offers_saved_glb():
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    host = (CORE / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    assert "if self._view is None:" in host
    assert "عارض TalkingHead المحلي غير متاح" in host
    assert "إعادة تحميل موديل GLB المحفوظ محليًا" in display
    assert "self._renderer.clear_model()" in display



def test_saved_glb_and_vrm_menu_actions_reload_their_own_selected_format():
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    assert "def load_saved_vrm(self)" in display
    assert "def load_saved_glb(self)" in display
    assert "saved_vrm.triggered.connect(self.load_saved_vrm)" in display
    assert "saved_glb.triggered.connect(self.load_saved_glb)" in display
    assert "def load_saved_model(self)" in display



def test_display_routes_all_virtual_prop_and_notification_interactions_to_talkinghead():
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    assert "def available_gestures(self)" in display
    assert "from luna_avatar_interaction_contract import VRM_GESTURE_REACTIONS, gestures_for_renderer" in display
    assert "return gestures_for_renderer(renderer, getattr(self._fallback, \"GESTURES\", ()))" in display
    assert "def transfer_virtual_prop(" in display
    assert "return self._talkinghead.transfer_virtual_prop(hand)" in display
    assert "def notify_side_panel(" in display
    assert "return self._talkinghead.notify_side_panel(title, body, tone, ttl_ms)" in display
    assert "def clear_side_notifications(" in display
    assert "return self._talkinghead.clear_side_notifications()" in display
    assert 'VRM_GESTURE_REACTIONS.get(key)' in display
    assert 'self._fallback.react(reaction)' in display
    assert '"laser", "card"' in (ROOT / "modules" / "core" / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")


def test_identity_menu_is_built_from_the_real_registry_and_shown_in_the_avatar_menu():
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    assert "from luna_avatar_identity import IDENTITY_SLOTS, SLOT_LABELS_AR, load_identity_manager" in display
    assert "self._identity_manager = load_identity_manager()" in display
    assert 'QMenu("هوية LUNA ومظهرها", parent)' in display
    assert "identity_menu = self._build_identity_menu(menu)" in display
    assert "menu.addMenu(identity_menu)" in display
    assert "action.setEnabled(False)" in display


def test_model_variant_switch_runs_the_renderer_before_touching_the_registry():
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    block = display.split("def apply_model_variant", 1)[1].split("def _load_model_for_variant", 1)[0]
    renderer_pos = block.index("load_talkinghead_model_file(candidate)")
    registry_pos = block.index('set_variant("model", variant_id)')
    persona_pos = block.index("apply_persona_look(")
    assert renderer_pos < registry_pos < persona_pos
    assert "مرشح Aria غير مُجهّز على هذا الجهاز" in block
    assert "npm run prepare:aria-candidate" in block


def test_persona_look_follows_the_model_actually_loaded():
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    assert "from luna_avatar_look import apply_persona_look, aria_candidate_path, persona_look" in display
    assert display.count("self._sync_persona_look_with_reality()") >= 4
    sync_block = display.split("def _sync_persona_look_with_reality", 1)[1].split("def _loaded_model_variant", 1)[0]
    assert 'current.get("model") == loaded' in sync_block
    variant_block = display.split("def _loaded_model_variant", 1)[1].split("def _build_identity_menu", 1)[0]
    assert '"aria-photorealistic"' in variant_block
    assert '"rocketbox-baseline"' in variant_block


def test_revert_and_reset_are_wired_to_the_registry_and_persona():
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    revert_block = display.split("def revert_identity_look", 1)[1].split("def reset_identity_look", 1)[0]
    assert "self._identity_manager.revert()" in revert_block
    assert "apply_persona_look(self._base_dir, restored)" in revert_block
    reset_block = display.split("def reset_identity_look", 1)[1].split("def _show_avatar_menu", 1)[0]
    assert "variants(slot)[0].id" in reset_block
    assert "apply_persona_look(self._base_dir, self._identity_manager.active_look())" in reset_block


def test_saved_persona_sliders_are_forwarded_to_qt_and_talkinghead_avatar_paths():
    root = Path(__file__).resolve().parents[1]
    display = (root / "modules" / "core" / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    host = (root / "modules" / "core" / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    visual = (root / "modules" / "core" / "core_vision" / "lok_visual_avatar.py").read_text(encoding="utf-8")
    main = (root / "main.py").read_text(encoding="utf-8")

    assert "def set_persona_profile" in display
    assert "self._fallback.set_persona_profile(profile)" in display
    assert "self._talkinghead.set_persona_profile(profile)" in display
    assert "window.VEIOAvatar && window.VEIOAvatar.setPersonaProfile(" in host
    assert "self._persona_profile[\"expression\"]" in visual
    assert "build_avatar_persona_profile(PARTIAL_FEATURES.state)" in main
    assert "_sync_luna_avatar_persona()" in main
