"""Unified LUNA avatar surface: TalkingHead default, local VRM option, Qt fallback."""
from __future__ import annotations

from pathlib import Path
from time import monotonic

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QFileDialog, QMenu, QMessageBox, QStackedLayout, QSizePolicy, QWidget

from lok_visual_avatar import VisualAvatar
from luna_avatar_gaze import GazePolicy, semantic_offset
from luna_avatar_identity import IDENTITY_SLOTS, SLOT_LABELS_AR, load_identity_manager
from luna_avatar_interaction_contract import VRM_GESTURE_REACTIONS, gestures_for_renderer
from luna_avatar_host import LunaAvatarHost
from luna_avatar_look import apply_persona_look, aria_candidate_path, persona_look
from luna_avatar_performance import AvatarPerformanceProfile
from luna_vrm_renderer import AvatarModelError, LunaAvatarModelStore, LunaVrmRenderer
from luna_avatar_presentation import normalize_avatar_presentation, resolve_avatar_presentation_effects


class LunaAvatarDisplay(QWidget):
    """One behavior controller shared by the bundled GLB, user VRM and Qt renderer."""

    def __init__(self, base_dir: str | Path, parent: QWidget | None = None):
        super().__init__(parent)
        self._base_dir = Path(base_dir).expanduser().resolve()
        self._settings = QSettings("VEIO", "VEIO")
        self._store = LunaAvatarModelStore(self._base_dir)
        self._fallback = VisualAvatar()
        self._talkinghead = LunaAvatarHost(self, controller=self._fallback)
        self._renderer: LunaVrmRenderer | None = None
        self._active_renderer = "talkinghead"
        self._gaze_policy = GazePolicy()
        self._gaze_policy_active = False
        self._legacy_attention_active = False
        self._last_gaze_signature = None
        self._performance_profile: AvatarPerformanceProfile | None = None
        self._identity_manager = None
        self._identity_revertable = False
        try:
            self._identity_manager = load_identity_manager()
        except (OSError, ValueError):
            self._identity_manager = None

        self.setObjectName("lunaAvatarDisplay")
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setFixedSize(276, 360)

        self._stack = QStackedLayout(self)
        self._stack.setContentsMargins(0, 0, 0, 0)
        self._stack.setSpacing(0)
        self._stack.addWidget(self._talkinghead)
        self._stack.setCurrentWidget(self._talkinghead)

        self._fallback.modelImportRequested.connect(self.choose_model)
        self._fallback.savedModelRequested.connect(self.load_saved_model)
        self._fallback.simpleAvatarRequested.connect(self.show_fallback)
        self._fallback.talkingHeadModelRequested.connect(self.show_talkinghead)
        self._talkinghead.contextMenuRequested.connect(self._show_avatar_menu)
        self._talkinghead.rendererModeChanged.connect(self._on_talkinghead_mode_changed)

        self._sync_timer = QTimer(self)
        self._sync_timer.setInterval(33)
        self._sync_timer.timeout.connect(self._sync_frame)
        self._sync_timer.start()

        self._cursor_gaze_timer = QTimer(self)
        self._cursor_gaze_timer.setInterval(140)
        self._cursor_gaze_timer.timeout.connect(self._track_cursor_gaze)
        self._cursor_gaze_timer.start()

        # Restore the last explicitly selected local avatar. Existing VRM saves
        # from older builds remain the default when no selection kind was recorded.
        saved_model = self._store.current_model()
        self._fallback.set_saved_model_available(saved_model is not None)
        default_kind = "vrm" if saved_model is not None else "default"
        selected_kind = str(self._settings.value("avatar/active_model_kind", default_kind) or "default")
        if selected_kind == "vrm" and saved_model and LunaVrmRenderer.is_available(self._base_dir)[0]:
            if self.load_model_file(saved_model.path, show_errors=False):
                self._sync_persona_look_with_reality()
                return
        elif selected_kind == "glb":
            saved_glb = str(self._settings.value("avatar/custom_glb_path", "") or "").strip()
            if saved_glb and Path(saved_glb).is_file():
                if self.load_talkinghead_model_file(saved_glb, show_errors=False):
                    self._sync_persona_look_with_reality()
                    return
            self._settings.remove("avatar/custom_glb_path")
            self._settings.setValue("avatar/active_model_kind", "default")
        self.show_talkinghead()
        self._sync_persona_look_with_reality()

    def _sync_persona_look_with_reality(self) -> None:
        """Persona profile follows the model that is actually loaded right now."""
        if self._identity_manager is None:
            return
        loaded = self._loaded_model_variant()
        if not loaded:
            return
        current = persona_look(self._base_dir)
        if current.get("model") == loaded:
            return
        apply_persona_look(self._base_dir, {**current, "model": loaded})

    @property
    def state(self) -> str:
        return self._fallback.state

    @property
    def motion_enabled(self) -> bool:
        return self._fallback.motion_enabled

    @property
    def follow_cursor(self) -> bool:
        return self._fallback.follow_cursor

    @property
    def behavior_frame(self) -> dict:
        return self._fallback.behavior_frame

    @property
    def last_motion_decision(self):
        return self._fallback.last_motion_decision

    @property
    def has_3d_model(self) -> bool:
        return self.renderer_mode in {"talkinghead", "vrm"}

    @property
    def renderer_mode(self) -> str:
        if self._active_renderer == "vrm":
            return "vrm"
        if self._active_renderer == "talkinghead" and self._talkinghead.renderer_mode in {"3d", "3d-loading"}:
            return "talkinghead"
        return "qt"

    def set_state(self, state: str) -> None:
        self._fallback.set_state(state)

    @property
    def available_gestures(self) -> tuple[str, ...]:
        """Return manual gestures supported by the currently active renderer."""
        if self._active_renderer == "vrm":
            renderer = "vrm"
        elif self._active_renderer == "talkinghead":
            host_mode = self._talkinghead.renderer_mode
            renderer = (
                "talkinghead" if host_mode == "3d"
                else "qt" if host_mode == "2d"
                else "loading"
            )
        else:
            renderer = "qt"
        return gestures_for_renderer(renderer, getattr(self._fallback, "GESTURES", ()))

    def play_gesture(self, name: str) -> bool:
        key = str(name or "").strip().lower()
        if self._active_renderer == "vrm":
            reaction = VRM_GESTURE_REACTIONS.get(key)
            return self._fallback.react(reaction) if reaction else False
        return self._fallback.play_gesture(key)

    def set_motion_enabled(self, enabled: bool) -> None:
        self._fallback.set_motion_enabled(enabled)

    @property
    def performance_profile(self) -> AvatarPerformanceProfile | None:
        return self._performance_profile

    def apply_performance_profile(self, profile: AvatarPerformanceProfile) -> dict[str, object]:
        """Apply the same bounded update budget to Qt, VRM sync and TalkingHead bridge."""
        if not isinstance(profile, AvatarPerformanceProfile):
            raise TypeError("profile must be an AvatarPerformanceProfile")
        fps = max(10, min(60, int(profile.renderer_fps_cap)))
        frame_interval_ms = max(16, min(100, int(round(1000.0 / fps))))
        behavior_tick_ms = max(16, min(100, int(profile.behavior_tick_ms)))
        self._fallback.set_performance_budget(
            frame_interval_ms,
            behavior_tick_ms,
            effects_level=profile.effects_level,
            idle_motion=profile.idle_motion,
            viseme_smoothing_ms=profile.viseme_smoothing_ms,
        )
        self._sync_timer.setInterval(frame_interval_ms)
        self._talkinghead.set_performance_budget(frame_interval_ms)
        self._talkinghead.set_frame_budget_fps(fps)
        self._performance_profile = profile
        return {
            "name": profile.name,
            "renderer_fps_cap": fps,
            "frame_interval_ms": frame_interval_ms,
            "behavior_tick_ms": behavior_tick_ms,
            "effects_level": profile.effects_level,
            "idle_motion": profile.idle_motion,
            "viseme_smoothing_ms": profile.viseme_smoothing_ms,
            "source": profile.source,
        }

    def set_follow_cursor(self, follow: bool) -> None:
        self._fallback.set_follow_cursor(follow)

    def set_persona_profile(self, profile: dict | None) -> None:
        """Apply explicit user style sliders to the shared Qt and TalkingHead paths."""
        self._fallback.set_persona_profile(profile)
        self._talkinghead.set_persona_profile(profile)


    def apply_presentation_cue(self, cue: dict) -> dict:
        """Apply a validated persona cue without granting task or screen authority."""
        normalized = normalize_avatar_presentation(cue)
        if not normalized:
            return {"ok": False, "reason": "no_valid_presentation_cue"}
        result = self._fallback.apply_presentation_cue(normalized)
        effects = resolve_avatar_presentation_effects(normalized)
        semantic_gaze = effects.get("semantic_gaze")
        if semantic_gaze:
            duration_ms = int(max(250, min(2500, float(effects.get("duration", 2.8)) * 1000)))
            self.set_semantic_gaze(semantic_gaze, duration_ms=duration_ms)
        return {
            **result,
            "presentation": dict(normalized),
            "semantic_gaze_applied": bool(semantic_gaze),
        }

    def set_presentation_context(self, cue: dict) -> dict:
        """Update avatar metadata while leaving its current motion untouched."""
        normalized = normalize_avatar_presentation(cue)
        return self._fallback.set_presentation_context(normalized)

    def set_verified_task_state(
        self,
        task_state: str,
        *,
        source: str,
        event_id: str,
        approval_state: str | None = None,
    ) -> bool:
        """Forward authoritative task state from VEIO's trusted runtime only."""
        return self._fallback.set_verified_task_state(
            task_state,
            source=source,
            event_id=event_id,
            approval_state=approval_state,
        )

    def set_emotion(
        self, emotion: str, intensity: float = 0.55, confidence: float = 1.0, duration: float = 3.5
    ) -> bool:
        return self._fallback.set_emotion(emotion, intensity, confidence, duration)

    def observe_user_text(self, text: str):
        return self._fallback.observe_user_text(text)

    def observe_avatar_text(self, text: str):
        return self._fallback.observe_avatar_text(text)

    def react(self, name: str, intensity: float = 1.0) -> bool:
        return self._fallback.react(name, intensity)

    def set_attention_target(self, x, y=0.0) -> None:
        # Keep the legacy normalized-target API for existing callers.
        self._gaze_policy.clear_all()
        self._gaze_policy_active = False
        self._legacy_attention_active = x is not None
        self._last_gaze_signature = None
        self._fallback.set_attention_target(x, y)

    def _track_cursor_gaze(self) -> None:
        if self._legacy_attention_active:
            return
        if not self.isVisible() or not self._fallback.follow_cursor:
            if self._gaze_policy.clear("cursor"):
                self._sync_gaze_policy()
            return
        point = QCursor.pos()
        self._gaze_policy.set_cursor(
            point.x(), point.y(), now_ms=self._gaze_now_ms(), hold_ms=500
        )
        self._gaze_policy_active = True
        self._sync_gaze_policy()

    @staticmethod
    def _gaze_now_ms() -> int:
        return int(monotonic() * 1000)

    def _activate_gaze_policy(self) -> None:
        self._gaze_policy_active = True
        self._last_gaze_signature = None
        self._sync_gaze_policy()

    def _sync_gaze_policy(self) -> None:
        if not self._gaze_policy_active:
            return
        decision = self._gaze_policy.resolve(now_ms=self._gaze_now_ms())
        signature = (decision.source, decision.target, decision.semantic)
        if signature == self._last_gaze_signature:
            return
        self._last_gaze_signature = signature
        if decision.source == "neutral":
            self._fallback.set_attention_target(None, 0.0)
            self._gaze_policy_active = False
            return
        if decision.target is not None:
            global_x, global_y = decision.target
            center = self.mapToGlobal(self.rect().center())
            x = max(-1.0, min(1.0, (float(global_x) - center.x()) / max(1.0, self.width() * 0.72)))
            y = max(-1.0, min(1.0, (float(global_y) - center.y()) / max(1.0, self.height() * 0.72)))
            self._fallback.set_attention_target(x, y)
            if self._active_renderer == "talkinghead":
                self._talkinghead.look_at_screen_point(
                    int(round(global_x)), int(round(global_y)), max(100, decision.hold_remaining_ms)
                )
            return
        if decision.semantic is not None:
            x, y = semantic_offset(decision.semantic)
            self._fallback.set_attention_target(x, y)
            if self._active_renderer == "talkinghead":
                self._talkinghead.set_attention_target(x, y, max(100, decision.hold_remaining_ms))

    def look_at_screen_point(self, global_x: int, global_y: int, duration_ms: int = 850) -> bool:
        """Aim LUNA at an approved screen point through the shared priority policy."""
        duration = max(250, min(2500, int(duration_ms)))
        self._gaze_policy.set_task_point(
            global_x, global_y, now_ms=self._gaze_now_ms(), hold_ms=duration
        )
        self._activate_gaze_policy()
        return self._active_renderer in {"talkinghead", "qt", "vrm"}

    def focus_screen_region(
        self, global_x: int, global_y: int, width: int, height: int, duration_ms: int = 850
    ) -> bool:
        """Focus the center of an approved UIA/web region using the gaze priority policy."""
        rect_width, rect_height = int(width), int(height)
        if rect_width <= 0 or rect_height <= 0:
            return False
        duration = max(250, min(2500, int(duration_ms)))
        self._gaze_policy.set_element(
            (global_x, global_y, global_x + rect_width, global_y + rect_height),
            now_ms=self._gaze_now_ms(),
            hold_ms=duration,
        )
        self._activate_gaze_policy()
        return self._active_renderer in {"talkinghead", "qt", "vrm"}

    def set_semantic_gaze(self, direction: str, duration_ms: int = 1500) -> None:
        self._gaze_policy.set_semantic(
            direction, now_ms=self._gaze_now_ms(), hold_ms=max(250, min(2500, int(duration_ms)))
        )
        self._activate_gaze_policy()

    def set_cursor_gaze(self, global_x: int, global_y: int, duration_ms: int = 1200) -> None:
        self._gaze_policy.set_cursor(
            global_x, global_y, now_ms=self._gaze_now_ms(), hold_ms=max(250, min(2500, int(duration_ms)))
        )
        self._activate_gaze_policy()

    def clear_gaze_source(self, source: str) -> bool:
        removed = self._gaze_policy.clear(source, now_ms=self._gaze_now_ms())
        self._activate_gaze_policy()
        return removed

    def set_viseme(self, name: str | None, weight: float = 0.0) -> None:
        self._fallback.set_viseme(name, weight)

    def set_audio_level(self, level: float) -> None:
        self._fallback.set_audio_level(level)

    def set_speech_prosody(
        self, pace: float = 1.0, energy: float = 0.0, emphasis: float = 0.0, pause: float = 0.0
    ) -> None:
        self._fallback.set_speech_prosody(pace, energy, emphasis, pause)

    def show_talkinghead(self) -> None:
        """Select the bundled default GLB and forget the custom active selection."""
        self._settings.setValue("avatar/active_model_kind", "default")
        self._settings.remove("avatar/custom_glb_path")
        if self._renderer is not None:
            self._renderer.set_active(False)
            self._renderer.clear_model()
        self._fallback.set_external_rendering(True)
        self._talkinghead.show_talkinghead()
        self._stack.setCurrentWidget(self._talkinghead)
        self._active_renderer = "talkinghead"
        self._on_talkinghead_mode_changed(self._talkinghead.renderer_mode)
        self._sync_persona_look_with_reality()

    def choose_talkinghead_model(self) -> None:
        """Open the local GLB picker to select a user-owned replacement character."""
        self.show_talkinghead()
        self._talkinghead.open_model_picker()

    def show_virtual_prop(self, prop: str, hand: str = "right") -> bool:
        """Show a supported virtual prop on the active TalkingHead renderer."""
        if self._active_renderer != "talkinghead":
            return False
        return self._talkinghead.show_virtual_prop(prop, hand)

    def clear_virtual_prop(self) -> bool:
        if self._active_renderer != "talkinghead":
            return False
        return self._talkinghead.clear_virtual_prop()

    def transfer_virtual_prop(self, hand: str | None = None) -> bool:
        """Transfer a held 3D prop to the opposite or requested hand."""
        if self._active_renderer != "talkinghead":
            return False
        return self._talkinghead.transfer_virtual_prop(hand)

    def get_virtual_prop_status(self) -> dict:
        if self._active_renderer != "talkinghead":
            return {
                "active": False, "prop": None, "hand": None,
                "ikApplied": False, "renderer_ready": False,
            }
        return self._talkinghead.get_virtual_prop_status()

    def notify_side_panel(
        self, title: str, body: str, tone: str = "neutral", ttl_ms: int = 6000
    ) -> bool:
        """Show a local, bounded 3D notification beside the active avatar."""
        if self._active_renderer != "talkinghead":
            return False
        return self._talkinghead.notify_side_panel(title, body, tone, ttl_ms)

    def clear_side_notifications(self) -> bool:
        if self._active_renderer != "talkinghead":
            return False
        return self._talkinghead.clear_side_notifications()

    def reset_model_view(self) -> None:
        if self._active_renderer == "vrm":
            self.show_talkinghead()
        self._talkinghead.reset_model_view()

    def load_model_file(self, file_path: str | Path, show_errors: bool = True) -> bool:
        """Import a local VRM as an alternative to the default GLB; it is saved locally."""
        available, reason = LunaVrmRenderer.is_available(self._base_dir)
        if not available:
            if show_errors:
                QMessageBox.information(
                    self,
                    "عارض LUNA ثلاثي الأبعاد",
                    reason + "\n\nشغّل tools\\build_luna_vrm_viewer.bat بعد تثبيت Node.js 22+، ثم أعد المحاولة.",
                )
            return False

        try:
            model = self._store.import_model(file_path)
            self._fallback.set_saved_model_available(True)
            if self._renderer is None:
                renderer = LunaVrmRenderer(self._base_dir, self)
                renderer.contextMenuRequested.connect(self._show_avatar_menu)
                renderer.statusChanged.connect(self._on_renderer_status)
                self._stack.addWidget(renderer)
                self._renderer = renderer
            self._talkinghead.set_active(False)
            self._fallback.set_external_rendering(True)
            self._renderer.set_model(model.path)
            self._renderer.set_active(True)
            self._stack.setCurrentWidget(self._renderer)
            self._active_renderer = "vrm"
            self._settings.setValue("avatar/active_model_kind", "vrm")
            self._settings.remove("avatar/custom_glb_path")
            self.setFixedSize(276, 360)
            self._sync_frame()
            return True
        except (AvatarModelError, RuntimeError, OSError) as error:
            if show_errors:
                QMessageBox.warning(self, "تعذر تحميل شخصية LUNA", str(error))
            # Do not leave the WebEngine page paused after a failed VRM import.
            self.show_talkinghead()
            return False

    def load_talkinghead_model_file(self, file_path: str | Path, show_errors: bool = True) -> bool:
        """Select a local GLB for TalkingHead and remember its path for next launch."""
        try:
            source = Path(file_path).expanduser().resolve()
            if source.suffix.lower() != ".glb":
                raise ValueError("اختَر موديل GLB لعارض TalkingHead.")
            if self._renderer is not None:
                self._renderer.set_active(False)
                self._renderer.clear_model()
            self._fallback.set_external_rendering(True)
            self._talkinghead.show_talkinghead()
            if not self._talkinghead.load_model_file(source):
                raise RuntimeError("عارض TalkingHead المحلي غير جاهز لاستيراد موديل GLB.")
            self._stack.setCurrentWidget(self._talkinghead)
            self._active_renderer = "talkinghead"
            self._settings.setValue("avatar/custom_glb_path", str(source))
            self._settings.setValue("avatar/active_model_kind", "glb")
            self.setFixedSize(276, 360)
            return True
        except (OSError, RuntimeError, ValueError) as error:
            if show_errors:
                QMessageBox.warning(self, "تعذر تحميل شخصية LUNA", str(error))
            self.show_talkinghead()
            return False

    def load_saved_vrm(self) -> None:
        model = self._store.current_model()
        self._fallback.set_saved_model_available(model is not None)
        if model is None:
            QMessageBox.information(self, "شخصية LUNA", "لا توجد شخصية VRM محفوظة على هذا الجهاز.")
            return
        self.load_model_file(model.path)

    def load_saved_glb(self) -> None:
        saved_glb = str(self._settings.value("avatar/custom_glb_path", "") or "").strip()
        if saved_glb and Path(saved_glb).is_file():
            self.load_talkinghead_model_file(saved_glb)
            return
        QMessageBox.information(self, "شخصية LUNA", "ملف GLB المحفوظ لم يعد موجودًا على هذا الجهاز.")

    def load_library_model(self, model_id: str, show_errors: bool = True) -> bool:
        """Activate one previously imported model from the local VRM library."""
        entries = {entry["id"]: entry for entry in self._store.list_library_models()}
        entry = entries.get(str(model_id or "").strip().lower())
        if entry is None:
            if show_errors:
                QMessageBox.information(self, "مكتبة شخصيات LUNA", "الشخصية لم تعد موجودة في المكتبة المحلية.")
            return False
        return self.load_model_file(
            self._store.library_root / entry["file_name"],
            show_errors=show_errors,
        )

    def remove_library_entry(self, model_id: str, show_confirmation: bool = True) -> bool:
        """Remove an inactive VRM library entry after an explicit local confirmation."""
        entries = {entry["id"]: entry for entry in self._store.list_library_models()}
        entry = entries.get(str(model_id or "").strip().lower())
        if entry is None:
            return False
        if entry.get("active"):
            QMessageBox.information(
                self,
                "مكتبة شخصيات LUNA",
                "لا يمكن إزالة الشخصية النشطة. فعّل شخصية أخرى أولًا.",
            )
            return False
        if show_confirmation:
            label = str(entry.get("title") or entry.get("file_name") or "هذه الشخصية")[:100]
            answer = QMessageBox.question(
                self,
                "إزالة شخصية من المكتبة",
                f"هل تريد إزالة «{label}» من مكتبة هذا الجهاز؟ لن يتم حذف الملف الأصلي الذي استوردته.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return False
        return self._store.remove_library_model(str(model_id))

    def load_saved_model(self) -> None:
        """Restore whichever custom avatar type was selected most recently."""
        selected_kind = str(self._settings.value("avatar/active_model_kind", "vrm") or "vrm")
        if selected_kind == "glb":
            self.load_saved_glb()
        else:
            self.load_saved_vrm()

    def choose_model(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "اختيار شخصية LUNA",
            "",
            "Avatar models (*.vrm *.glb);;VRM Avatar (*.vrm);;GLB Avatar (*.glb)",
        )
        if path:
            self.load_avatar_file(path)

    def load_avatar_file(self, file_path: str | Path, show_errors: bool = True) -> bool:
        """Route the single local model picker to the correct format-specific renderer."""
        extension = Path(file_path).suffix.lower()
        if extension == ".vrm":
            return self.load_model_file(file_path, show_errors=show_errors)
        if extension == ".glb":
            return self.load_talkinghead_model_file(file_path, show_errors=show_errors)
        if show_errors:
            QMessageBox.information(self, "شخصية LUNA", "الصيغ المدعومة هي VRM وGLB فقط.")
        return False

    def show_fallback(self) -> None:
        """Return to the low-resource painter avatar, without deleting saved VRM state."""
        if self._renderer is not None:
            self._renderer.set_active(False)
            self._renderer.clear_model()
        self._fallback.set_external_rendering(False)
        self._talkinghead.show_qt_fallback()
        self._stack.setCurrentWidget(self._talkinghead)
        self._active_renderer = "qt"
        self.setFixedSize(120, 140)

    def remove_model(self) -> None:
        """Remove the saved VRM and remembered custom GLB selection; restore default."""
        self._store.remove_model()
        self._fallback.set_saved_model_available(False)
        self._settings.remove("avatar/custom_glb_path")
        self._settings.setValue("avatar/active_model_kind", "default")
        self.show_talkinghead()

    def _sync_frame(self) -> None:
        self._sync_gaze_policy()
        if self._renderer is None or self._active_renderer != "vrm":
            return
        self._renderer.set_frame(self._fallback.behavior_frame)

    def _on_talkinghead_mode_changed(self, mode: str) -> None:
        if self._active_renderer != "talkinghead":
            return
        if mode in {"3d", "3d-loading"}:
            self.setFixedSize(276, 360)
        else:
            self.setFixedSize(120, 140)

    def _on_renderer_status(self, message: str) -> None:
        if str(message).startswith("تعذر"):
            self.show_talkinghead()

    def _loaded_model_variant(self) -> str:
        """The model-slot variant matching what is actually loaded right now."""
        if self._active_renderer in {"vrm", "qt"}:
            return ""
        saved_glb = str(self._settings.value("avatar/custom_glb_path", "") or "").strip()
        candidate = aria_candidate_path(self._base_dir)
        if candidate is not None and saved_glb == str(candidate):
            return "aria-photorealistic"
        return "rocketbox-baseline"

    def _build_identity_menu(self, parent: QMenu) -> QMenu | None:
        """هوية LUNA: خيارات حقيقية فقط — الخانات المدمجة معطّلة ومعلَّمة بصدق."""
        if self._identity_manager is None:
            return None
        menu = QMenu("هوية LUNA ومظهرها", parent)
        loaded_variant = self._loaded_model_variant()
        for slot in IDENTITY_SLOTS:
            variants = self._identity_manager.variants(slot)
            slot_menu = menu.addMenu(SLOT_LABELS_AR[slot])
            for variant in variants:
                action = slot_menu.addAction(variant.label_ar)
                action.setCheckable(True)
                if slot == "model":
                    action.setChecked(variant.id == loaded_variant)
                    action.triggered.connect(
                        lambda checked=False, variant_id=variant.id: self.apply_model_variant(variant_id)
                    )
                else:
                    action.setChecked(True)
                    action.setEnabled(False)
        menu.addSeparator()
        revert_action = menu.addAction("الرجوع عن آخر تغيير في المظهر")
        revert_action.setEnabled(self._identity_revertable)
        revert_action.triggered.connect(self.revert_identity_look)
        reset_action = menu.addAction("استعادة المظهر الافتراضي")
        reset_action.triggered.connect(self.reset_identity_look)
        return menu

    def apply_model_variant(self, variant_id: str) -> bool:
        """Switch the real renderer first; only real success updates the look."""
        if self._identity_manager is None:
            return False
        variant_id = str(variant_id)
        if variant_id == self._loaded_model_variant():
            return True
        if variant_id == "aria-photorealistic":
            candidate = aria_candidate_path(self._base_dir)
            if candidate is None:
                QMessageBox.information(
                    self,
                    "مرشح Aria المحلي",
                    "مرشح Aria غير مُجهّز على هذا الجهاز.\n"
                    "شغّل npm run prepare:aria-candidate داخل modules/avatar3d أولًا.",
                )
                return False
            ok = self.load_talkinghead_model_file(candidate)
        elif variant_id == "rocketbox-baseline":
            self.show_talkinghead()
            ok = True
        else:
            return False
        if not ok:
            return False
        try:
            self._identity_manager.set_variant("model", variant_id)
        except KeyError:
            return False
        self._identity_revertable = True
        apply_persona_look(self._base_dir, self._identity_manager.active_look())
        return True

    def _load_model_for_variant(self, variant_id: str) -> bool:
        if variant_id == "aria-photorealistic":
            candidate = aria_candidate_path(self._base_dir)
            if candidate is None:
                return False
            return self.load_talkinghead_model_file(candidate, show_errors=False)
        self.show_talkinghead()
        return True

    def revert_identity_look(self) -> bool:
        if self._identity_manager is None or not self._identity_revertable:
            return False
        restored = self._identity_manager.revert()
        if restored is None:
            self._identity_revertable = False
            return False
        self._load_model_for_variant(str(restored.get("model", "")))
        apply_persona_look(self._base_dir, restored)
        return True

    def reset_identity_look(self) -> bool:
        if self._identity_manager is None:
            return False
        for slot in IDENTITY_SLOTS:
            try:
                self._identity_manager.set_variant(slot, self._identity_manager.variants(slot)[0].id)
            except KeyError:
                continue
        self._identity_revertable = True
        self._load_model_for_variant(self._identity_manager.active_look().get("model", ""))
        apply_persona_look(self._base_dir, self._identity_manager.active_look())
        return True

    def _show_avatar_menu(self) -> None:
        menu = QMenu(self)
        use_default = menu.addAction("استخدام شخصية LUNA البشرية الافتراضية (GLB)")
        use_default.triggered.connect(self.show_talkinghead)
        load_glb = menu.addAction("تحميل / تغيير موديل محلي (GLB أو VRM)…")
        load_glb.triggered.connect(self.choose_model)
        identity_menu = self._build_identity_menu(menu)
        if identity_menu is not None:
            menu.addMenu(identity_menu)
        menu.addSeparator()
        import_vrm = menu.addAction("استيراد موديل VRM…")
        import_vrm.triggered.connect(self.choose_model)
        saved_vrm = menu.addAction("عرض شخصية VRM النشطة")
        saved_vrm.setEnabled(self._store.current_model() is not None)
        saved_vrm.triggered.connect(self.load_saved_vrm)
        library_entries = self._store.list_library_models()
        if library_entries:
            library_menu = menu.addMenu(f"مكتبة شخصيات LUNA ({len(library_entries)})")
            for entry in library_entries[:20]:
                title = str(entry.get("title") or "شخصية بلا اسم")[:60]
                author = str(entry.get("author") or "").strip()[:28]
                license_name = str(entry.get("license_name") or "").strip()[:24]
                details = [item for item in (author, license_name) if item]
                label = title + (f" — {' · '.join(details)}" if details else "")
                if entry.get("active"):
                    label = "✓ " + label
                action = library_menu.addAction(label)
                action.setCheckable(True)
                action.setChecked(bool(entry.get("active")))
                action.triggered.connect(
                    lambda checked=False, model_id=entry["id"]: self.load_library_model(model_id)
                )
            inactive_models = [entry for entry in library_entries if not entry.get("active")]
            if inactive_models:
                remove_menu = menu.addMenu("إزالة شخصية غير نشطة من المكتبة")
                for entry in inactive_models[:20]:
                    title = str(entry.get("title") or entry.get("file_name") or "شخصية بلا اسم")[:70]
                    remove_action = remove_menu.addAction(title)
                    remove_action.triggered.connect(
                        lambda checked=False, model_id=entry["id"]: self.remove_library_entry(model_id)
                    )
            if len(library_entries) > 20:
                library_menu.addSection(f"تظهر أول 20 شخصية من أصل {len(library_entries)}")
        saved_glb_path = str(self._settings.value("avatar/custom_glb_path", "") or "").strip()
        saved_glb = menu.addAction("إعادة تحميل موديل GLB المحفوظ محليًا")
        saved_glb.setEnabled(bool(saved_glb_path) and Path(saved_glb_path).is_file())
        saved_glb.triggered.connect(self.load_saved_glb)
        if self._store.current_model() is not None or (saved_glb_path and Path(saved_glb_path).is_file()):
            remove_vrm = menu.addAction("إزالة الموديل المخصص المحفوظ")
            remove_vrm.triggered.connect(self.remove_model)
        menu.addSeparator()
        fallback = menu.addAction("العودة إلى الأفاتار الخفيف")
        fallback.triggered.connect(self.show_fallback)
        menu.exec(QCursor.pos())

    def contextMenuEvent(self, event) -> None:  # noqa: N802 - Qt override
        event.accept()
        self._show_avatar_menu()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        self._sync_timer.stop()
        if self._renderer is not None:
            self._renderer.stop()
        self._talkinghead.close()
        super().closeEvent(event)


__all__ = ["LunaAvatarDisplay"]
