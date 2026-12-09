"""Unified LUNA avatar surface: keeps the Qt fallback and optional VRM view in sync."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QFileDialog, QMenu, QMessageBox, QStackedLayout, QSizePolicy, QWidget

from lok_visual_avatar import VisualAvatar
from luna_vrm_renderer import AvatarModelError, LunaAvatarModelStore, LunaVrmRenderer


class LunaAvatarDisplay(QWidget):
    """A stable API for the existing 2D avatar and an optional human VRM renderer."""

    def __init__(self, base_dir: str | Path, parent: QWidget | None = None):
        super().__init__(parent)
        self._base_dir = Path(base_dir).expanduser().resolve()
        self._store = LunaAvatarModelStore(self._base_dir)
        self._fallback = VisualAvatar()
        self._renderer: LunaVrmRenderer | None = None
        self._saved_follow_cursor = self._fallback.follow_cursor

        self.setObjectName("lunaAvatarDisplay")
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setFixedSize(120, 140)

        self._stack = QStackedLayout(self)
        self._stack.setContentsMargins(0, 0, 0, 0)
        self._stack.setSpacing(0)
        self._stack.addWidget(self._fallback)
        self._stack.setCurrentWidget(self._fallback)

        self._fallback.modelImportRequested.connect(self.choose_model)
        self._fallback.savedModelRequested.connect(self.load_saved_model)
        self._fallback.simpleAvatarRequested.connect(self.show_fallback)

        self._sync_timer = QTimer(self)
        self._sync_timer.setInterval(33)
        self._sync_timer.timeout.connect(self._sync_frame)
        self._sync_timer.start()

        # A user-imported model is restored only when the optional renderer assets
        # are already present. A clean install remains lightweight and starts as 2D.
        saved_model = self._store.current_model()
        self._fallback.set_saved_model_available(saved_model is not None)
        if saved_model and LunaVrmRenderer.is_available(self._base_dir)[0]:
            self.load_model_file(saved_model.path, show_errors=False)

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
    def has_3d_model(self) -> bool:
        return self._renderer is not None and self._stack.currentWidget() is self._renderer

    def set_state(self, state: str) -> None:
        self._fallback.set_state(state)

    def play_gesture(self, name: str) -> bool:
        return self._fallback.play_gesture(name)

    def set_motion_enabled(self, enabled: bool) -> None:
        self._fallback.set_motion_enabled(enabled)

    def set_follow_cursor(self, follow: bool) -> None:
        self._fallback.set_follow_cursor(follow)

    def set_emotion(self, emotion: str, intensity: float = 0.55, confidence: float = 1.0,
                    duration: float = 3.5) -> bool:
        return self._fallback.set_emotion(emotion, intensity, confidence, duration)

    def observe_user_text(self, text: str):
        return self._fallback.observe_user_text(text)

    def react(self, name: str, intensity: float = 1.0) -> bool:
        return self._fallback.react(name, intensity)

    def set_attention_target(self, x, y=0.0) -> None:
        self._fallback.set_attention_target(x, y)

    def set_viseme(self, name: str | None, weight: float = 0.0) -> None:
        self._fallback.set_viseme(name, weight)

    def set_audio_level(self, level: float) -> None:
        self._fallback.set_audio_level(level)

    def load_model_file(self, file_path: str | Path, show_errors: bool = True) -> bool:
        """Import a local VRM model, then switch the view only after validation."""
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
            self._renderer.set_model(model.path)
            self._saved_follow_cursor = self._fallback.follow_cursor
            self._fallback.set_external_rendering(True)
            self._stack.setCurrentWidget(self._renderer)
            self.setFixedSize(276, 360)
            self._renderer.set_active(True)
            self._sync_frame()
            return True
        except (AvatarModelError, RuntimeError, OSError) as error:
            if show_errors:
                QMessageBox.warning(self, "تعذر تحميل شخصية LUNA", str(error))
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
            self,
            "اختيار شخصية LUNA ثلاثية الأبعاد",
            "",
            "VRM Avatar (*.vrm)",
        )
        if path:
            self.load_model_file(path)

    def show_fallback(self) -> None:
        if self._renderer is not None:
            self._renderer.set_active(False)
            self._renderer.clear_model()
        self._fallback.set_external_rendering(False)
        self._fallback.set_follow_cursor(self._saved_follow_cursor)
        self._stack.setCurrentWidget(self._fallback)
        self.setFixedSize(120, 140)

    def remove_model(self) -> None:
        self.show_fallback()
        self._store.remove_model()
        self._fallback.set_saved_model_available(False)

    def _sync_frame(self) -> None:
        if self._renderer is None or self._stack.currentWidget() is not self._renderer:
            return
        self._renderer.set_frame(self._fallback.behavior_frame)

    def _on_renderer_status(self, message: str) -> None:
        if str(message).startswith("تعذر"):
            self.show_fallback()

    def _show_avatar_menu(self) -> None:
        menu = QMenu(self)
        import_action = menu.addAction("تحميل / تغيير شخصية LUNA ثلاثية الأبعاد…")
        import_action.triggered.connect(self.choose_model)
        fallback_action = menu.addAction("العودة للأفاتار الخفيف")
        fallback_action.triggered.connect(self.show_fallback)
        if self._store.current_model() is not None:
            remove_action = menu.addAction("إزالة نموذج LUNA المحفوظ محليًا")
            remove_action.triggered.connect(self.remove_model)
        menu.exec(QCursor.pos())

    def contextMenuEvent(self, event) -> None:  # noqa: N802 - Qt override
        event.accept()
        self._show_avatar_menu()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        self._sync_timer.stop()
        if self._renderer is not None:
            self._renderer.stop()
        super().closeEvent(event)


__all__ = ["LunaAvatarDisplay"]
