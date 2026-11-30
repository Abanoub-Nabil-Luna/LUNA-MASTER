"""Source-level checks for the VisualAvatar feature (Qt runtime is optional)."""
from pathlib import Path


def test_avatar_module_has_all_runtime_states():
    source = (Path(__file__).resolve().parents[1] / "modules" / "core" / "lok_visual_avatar.py").read_text(encoding="utf-8")
    for state in ("ready", "listening", "thinking", "speaking", "error", "offline"):
        assert f'"{state}"' in source


def test_avatar_uses_no_external_assets_or_network():
    source = (Path(__file__).resolve().parents[1] / "modules" / "core" / "lok_visual_avatar.py").read_text(encoding="utf-8").lower()
    assert "http://" not in source and "https://" not in source
    assert "load(" not in source
    assert "qtimer" in source and "qpainter" in source
