from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import lok_ui_kit as UI

def test_user_and_loky_messages_embed_avatar_images():
    user_html = UI.render_message_html("أنت", "اختبار")
    loky_html = UI.render_message_html("LOKY", "أهلاً")
    assert "data:image/png;base64," in user_html
    assert "data:image/png;base64," in loky_html
    assert "width='42'" in user_html and "width='42'" in loky_html

def test_avatar_assets_exist():
    assets = ROOT / "assets" / "chat_avatars"
    assert (assets / "user_avatar.png").is_file()
    assert (assets / "loky_avatar.png").is_file()
