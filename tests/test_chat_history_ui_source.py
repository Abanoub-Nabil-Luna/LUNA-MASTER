from pathlib import Path


def _main_source():
    return (Path(__file__).resolve().parents[1] / 'main.py').read_text(encoding='utf-8')


def test_chat_history_search_and_context_menu_are_wired():
    source = _main_source()
    assert "chat_search.textChanged.connect(refresh_chat_list)" in source
    assert "chat_list.customContextMenuRequested.connect(manage_chat_context_menu)" in source
    assert "QInputDialog.getText" in source


def test_chat_history_pin_delete_and_persistence_are_implemented():
    source = _main_source()
    assert "session['pinned'] = not bool(session.get('pinned'))" in source
    assert "chat_data()['sessions'] = [s for s in chat_data()['sessions'] if s.get('id') != session.get('id')]" in source
    assert "persist_chats(); render_active_session()" in source
