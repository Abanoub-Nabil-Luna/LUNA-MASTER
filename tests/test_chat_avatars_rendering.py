from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "modules" / "core"))

import lok_ui_kit as UI
from lok_avatars import AvatarStore


def test_user_and_luna_messages_embed_avatar_images():
    user_html = UI.render_message_html("أنت", "اختبار")
    luna_html = UI.render_message_html("LUNA", "أهلاً")
    assert "data:image/png;base64," in user_html
    assert "data:image/png;base64," in luna_html
    assert "width='42'" in user_html and "width='42'" in luna_html


def test_avatar_assets_exist():
    assets = ROOT / "assets" / "chat_avatars"
    assert (assets / "user_avatar.png").is_file()
    assert (assets / "luna_avatar.png").is_file()


def test_avatar_store_migrates_legacy_loky_role_to_luna(tmp_path):
    old_image = tmp_path / "old-assistant.png"
    old_image.write_bytes(b"legacy-path-only")
    avatar_dir = tmp_path / "lok_data" / "avatars"
    avatar_dir.mkdir(parents=True)
    (avatar_dir / "avatars.json").write_text(
        json.dumps({"enabled": True, "user": "", "loky": str(old_image)}),
        encoding="utf-8",
    )

    store = AvatarStore(tmp_path)
    assert store.cfg["luna"] == str(old_image)
    assert store.custom_source("luna") == str(old_image)
    assert store.custom_source("loky") == str(old_image)

    store.reset("loky")
    assert store.cfg["luna"] == ""
