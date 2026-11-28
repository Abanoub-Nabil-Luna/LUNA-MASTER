from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")


def test_assistant_message_preserves_previous_scroll_position():
    assert "QTimer.singleShot(0, lambda value=previous_scroll: _restore_chat_scroll(value))" in SOURCE
    assert "def _restore_chat_scroll(value):" in SOURCE


def test_user_message_scrolls_to_its_own_new_message():
    assert "if is_user_message:" in SOURCE
    assert "QTimer.singleShot(0, scroll_chat_to_end)" in SOURCE


def test_auto_scroll_is_not_triggered_when_busy_starts():
    busy = SOURCE.split("def set_busy(busy):", 1)[1].split("def finish_attached_files", 1)[0]
    assert "scroll_chat_to_end" not in busy


def test_manual_latest_message_button_is_present_and_connected():
    assert "chat_follow_button = QPushButton('↓ أحدث رسالة')" in SOURCE
    assert "chat_follow_button.clicked.connect(lambda: scroll_chat_to_end())" in SOURCE
