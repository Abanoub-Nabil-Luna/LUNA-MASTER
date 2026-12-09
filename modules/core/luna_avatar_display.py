"""Unified LUNA avatar surface: TalkingHead default, local VRM option, Qt fallback."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QFileDialog, QMenu, QMessageBox, QStackedLayout, QSizePolicy, QWidget

from lok_visual_avatar import VisualAvatar
from luna_avatar_host import LunaAvatarHost
from luna_vrm_renderer import AvatarModelError, LunaAvatarModelStore, LunaVrmRenderer


class LunaAvatarDisplay(QWidget):
    """One behavior controller shared by the bundled GLB, user VRM and Qt renderer."""

    def __init__(self, base_dir: str | Path, parent: QWidget | None = None):
        super().__init__(parent)
        self._base_dir = Path(base_dir).expanduser().resolve()
        self._store = LunaAvatarModelStore(self._base_dir)
        self._fallback = VisualAvatar()
        self._talkinghead = LunaAvatarHost(self, controller=self._fallback)
        self._renderer: LunaVrmRenderer | None = None
        self._active_renderer = "talkinghead"
        self._companion_scale = 1.0
        self._screen_focus_generation = 0

        self.setObjectName("lunaAvatarDisplay")
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._set_renderer_size(276, 360)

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

        # Preserve a model explicitly saved by the user in the previous VRM viewer.
        # A fresh install uses the bundled Rocketbox GLB as its default character.
        saved_model = self._store.current_model()
        self._fallback.set_saved_model_available(saved_model is not None)
        if saved_model and LunaVrmRenderer.is_available(self._base_dir)[0]:
            if self.load_model_file(saved_model.path, show_errors=False):
                return
        self.show_talkinghead()

    def _set_renderer_size(self, width: int, height: int) -> None:
        scale = max(0.40, min(1.50, float(self._companion_scale)))
        self.setFixedSize(round(width * scale), round(height * scale))

    def set_companion_scale(self, scale: float) -> None:
        """Scale only while LUNA is in its desktop companion; restore 1.0 in VEIO."""
        try:
            value = float(scale)
        except (TypeError, ValueError, OverflowError):
            return
        self._companion_scale = max(0.40, min(1.50, value))
        if self._active_renderer == "qt" or (
            self._active_renderer == "talkinghead"
            and self._talkinghead.renderer_mode not in {"3d", "3d-loading"}
        ):
            self._set_renderer_size(120, 140)
        else:
            self._set_renderer_size(276, 360)

    @property
    def companion_scale(self) -> float:
        return self._companion_scale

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

    def play_gesture(self, name: str) -> bool:
        return self._fallback.play_gesture(name)

    def set_motion_enabled(self, enabled: bool) -> None:
        self._fallback.set_motion_enabled(enabled)

    def set_follow_cursor(self, follow: bool) -> None:
        self._fallback.set_follow_cursor(follow)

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
        self._fallback.set_attention_target(x, y)

    def look_at_screen_point(self, global_x: int, global_y: int, duration_ms: int = 850) -> bool:
        """Aim LUNA at an approved screen point, then restore natural eye contact."""
        duration = max(100, min(2500, int(duration_ms)))
        center = self.mapToGlobal(self.rect().center())
        x = max(-1.0, min(1.0, (float(global_x) - center.x()) / max(1.0, self.width() * 0.72)))
        y = max(-1.0, min(1.0, (float(global_y) - center.y()) / max(1.0, self.height() * 0.72)))
        self._fallback.set_attention_target(x, y)
        self._screen_focus_generation += 1
        generation = self._screen_focus_generation
        QTimer.singleShot(duration, lambda token=generation: self._clear_screen_focus(token))
        if self._active_renderer == "talkinghead":
            return self._talkinghead.look_at_screen_point(global_x, global_y, duration)
        return self._active_renderer in {"qt", "vrm"}

    def _clear_screen_focus(self, generation: int) -> None:
        if generation == self._screen_focus_generation:
            self._fallback.set_attention_target(None, 0.0)

    def focus_screen_region(
        self, global_x: int, global_y: int, width: int, height: int, duration_ms: int = 850
    ) -> bool:
        """Focus the center of a screen region supplied by the approved vision tool."""
        center_x = int(global_x + max(0, width) / 2)
        center_y = int(global_y + max(0, height) / 2)
        return self.look_at_screen_point(center_x, center_y, duration_ms)

    def set_scene_prop(self, name: str) -> bool:
        if self._active_renderer == "talkinghead":
            if self._talkinghead.renderer_mode in {"3d", "3d-loading"}:
                return self._talkinghead.set_scene_prop(name)
        return False

    def play_scene_gesture(self, name: str) -> bool:
        """Use the same gesture names in the 3D and low-resource Qt renderers."""
        selected = str(name or "").strip().lower()
        if self._active_renderer == "talkinghead" and self._talkinghead.renderer_mode in {"3d", "3d-loading"}:
            return self._talkinghead.play_scene_gesture(selected)
        if selected in VisualAvatar.GESTURES:
            return self._fallback.play_gesture(selected)
        return False

    def set_viseme(self, name: str | None, weight: float = 0.0) -> None:
        self._fallback.set_viseme(name, weight)

    def set_audio_level(self, level: float) -> None:
        self._fallback.set_audio_level(level)

    def set_speech_prosody(
        self, pace: float = 1.0, energy: float = 0.0, emphasis: float = 0.0, pause: float = 0.0
    ) -> None:
        self._fallback.set_speech_prosody(pace, energy, emphasis, pause)

    def show_talkinghead(self) -> None:
        """Select the bundled Rocketbox GLB as the default human character."""
        if self._renderer is not None:
            self._renderer.set_active(False)
            self._renderer.clear_model()
        self._fallback.set_external_rendering(True)
        self._talkinghead.show_talkinghead()
        self._stack.setCurrentWidget(self._talkinghead)
        self._active_renderer = "talkinghead"
        self._on_talkinghead_mode_changed(self._talkinghead.renderer_mode)

    def choose_talkinghead_model(self) -> None:
        """Open the local GLB picker to select a user-owned replacement character."""
        self.show_talkinghead()
        self._talkinghead.open_model_picker()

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
            self._set_renderer_size(276, 360)
            self._sync_frame()
            return True
        except (AvatarModelError, RuntimeError, OSError) as error:
            if show_errors:
                QMessageBox.warning(self, "تعذر تحميل شخصية LUNA", str(error))
            # Do not leave the WebEngine page paused after a failed VRM import.
            self.show_talkinghead()
            return False

    def load_saved_model(self) -> None:
        model = self._store.current_model()
        self._fallback.set_saved_model_available(model is not None)
        if model is None:
            QMessageBox.information(self, "شخصية LUNA", "لا توجد شخصية VRM محفوظة على هذا الجهاز.")
            return
        self.load_model_file(model.path)

    def choose_model(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "اختيار شخصية LUNA بصيغة VRM", "", "VRM Avatar (*.vrm)"
        )
        if path:
            self.load_model_file(path)

    def show_fallback(self) -> None:
        """Return to the low-resource painter avatar, without deleting saved VRM state."""
        if self._renderer is not None:
            self._renderer.set_active(False)
            self._renderer.clear_model()
        self._fallback.set_external_rendering(False)
        self._talkinghead.show_qt_fallback()
        self._stack.setCurrentWidget(self._talkinghead)
        self._active_renderer = "qt"
        self._set_renderer_size(120, 140)

    def remove_model(self) -> None:
        self._store.remove_model()
        self._fallback.set_saved_model_available(False)
        self.show_talkinghead()

    def _sync_frame(self) -> None:
        if self._renderer is None or self._active_renderer != "vrm":
            return
        self._renderer.set_frame(self._fallback.behavior_frame)

    def _on_talkinghead_mode_changed(self, mode: str) -> None:
        if self._active_renderer != "talkinghead":
            return
        if mode in {"3d", "3d-loading"}:
            self._set_renderer_size(276, 360)
        else:
            self._set_renderer_size(120, 140)

    def _on_renderer_status(self, message: str) -> None:
        if str(message).startswith("تعذر"):
            self.show_talkinghead()

    def _show_avatar_menu(self) -> None:
        menu = QMenu(self)
        use_default = menu.addAction("استخدام شخصية LUNA البشرية الافتراضية (GLB)")
        use_default.triggered.connect(self.show_talkinghead)
        load_glb = menu.addAction("تحميل شخصية GLB أخرى داخل TalkingHead…")
        load_glb.triggered.connect(self.choose_talkinghead_model)
        menu.addSeparator()
        import_vrm = menu.addAction("تحميل / تغيير شخصية VRM خاصة…")
        import_vrm.triggered.connect(self.choose_model)
        saved_vrm = menu.addAction("عرض شخصية VRM المحفوظة محليًا")
        saved_vrm.setEnabled(self._store.current_model() is not None)
        saved_vrm.triggered.connect(self.load_saved_model)
        if self._store.current_model() is not None:
            remove_vrm = menu.addAction("إزالة شخصية VRM المحفوظة")
            remove_vrm.triggered.connect(self.remove_model)
        menu.addSeparator()
        looks_menu = menu.addMenu("مظهر LUNA")
        looks_menu.setEnabled(
            self._active_renderer == "talkinghead"
            and self._talkinghead.renderer_mode in {"3d", "3d-loading"}
        )
        daily_look = looks_menu.addAction("المظهر اليومي")
        daily_look.triggered.connect(lambda: self._talkinghead.load_look_profile("daily"))
        formal_look = looks_menu.addAction("المظهر الرسمي")
        formal_look.triggered.connect(lambda: self._talkinghead.load_look_profile("formal"))
        save_daily = looks_menu.addAction("حفظ الشخصية الحالية كمظهر يومي")
        save_daily.triggered.connect(lambda: self._talkinghead.save_current_look_profile("daily"))
        save_formal = looks_menu.addAction("حفظ الشخصية الحالية كمظهر رسمي")
        save_formal.triggered.connect(lambda: self._talkinghead.save_current_look_profile("formal"))
        props_menu = menu.addMenu("تفاعل مع عنصر افتراضي")
        props_menu.setEnabled(
            self._active_renderer == "talkinghead"
            and self._talkinghead.renderer_mode == "3d"
        )
        for label, prop in (("بدون عنصر", "none"), ("كوب", "mug"), ("هاتف", "phone"), ("لوحة مفاتيح", "keyboard")):
            action = props_menu.addAction(label)
            action.triggered.connect(lambda checked=False, selected=prop: self.set_scene_prop(selected))
        gestures_menu = menu.addMenu("حركات الجسم")
        for label, gesture in (
            ("افتح كفيك", "open_palms"),
            ("ارفع كتفيك", "shrug"),
            ("فكر وضع يدك على ذقنك", "think"),
            ("ضع يدك على وجهك", "facepalm"),
            ("أشر إلى شيء", "point"),
            ("اشرح بيديك", "explain"),
            ("قدّم/أشر إلى شيء", "present"),
            ("إبراز نقطة", "soft_emphasis"),
            ("ضع يدك على قلبك", "hand_on_heart"),
            ("امسك الهاتف", "phone_hold"),
            ("امسك الكوب", "hold_mug"),
            ("اكتب", "typing"),
            ("لوّح", "wave"),
            ("هز الرأس بالموافقة", "nod"),
        ):
            action = gestures_menu.addAction(label)
            action.triggered.connect(lambda checked=False, selected=gesture: self.play_scene_gesture(selected))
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
