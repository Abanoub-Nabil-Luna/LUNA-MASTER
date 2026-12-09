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
