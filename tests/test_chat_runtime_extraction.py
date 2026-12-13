# -*- coding: utf-8 -*-
"""حرس دفعة D2 (State Owner المحادثة): سجل المحادثات وسياق النموذج في modules/services/chat_runtime.py.

مثل tests/test_voice_runtime_extraction.py: يثبت أن الدوال منقولة حرفيًا، أن
عقد الربط صارم، أن main.py لم يعد يعرّفها ولا يملك حالة المحادثة، وأن
التهيئة تحدث في نفس موضع كتلة الإقلاع القديمة قبل أي استخدام.
"""
from __future__ import annotations

import ast
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
MAIN = (BASE / 'main.py').read_text(encoding='utf-8')
MODULE = (BASE / 'modules' / 'services' / 'chat_runtime.py').read_text(encoding='utf-8')

MOVED = (
    'new_session_data', 'active_session', 'persist_chats',
    'refresh_system_prompt', 'make_conversation_title',
    '_mirror_to_conversation', '_replace_mirrored_user_turn',
    'rebuild_conversation', 'extract_message_sources',
    'collect_session_sources',
)

OWNED_STATE = ('CHAT_DATA', 'CHAT_EVENT_STORE', 'conversation', 'attached_files')

REQUIRED = (
    'BASE_DIR', 'CHAT_HISTORY_PATH', 'SessionEventStore',
    'build_system_prompt', 'load_json', 'save_json', 'UI', 'PARTIAL_FEATURES',
)


def _top_level_funcs(src: str) -> set:
    tree = ast.parse(src)
    return {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}


def _module_tree() -> ast.Module:
    return ast.parse(MODULE)


def test_moved_functions_live_in_module_not_main():
    main_funcs = _top_level_funcs(MAIN)
    mod_funcs = _top_level_funcs(MODULE)
    for func in MOVED:
        assert func in mod_funcs, f'{func} missing from modules/services/chat_runtime.py'
        assert func not in main_funcs, f'{func} still defined in main.py'


def test_module_owns_chat_state_and_main_does_not():
    mod_stores = set()
    for node in _module_tree().body:
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        else:
            continue
        for t in targets:
            for x in ast.walk(t):
                if isinstance(x, ast.Name):
                    mod_stores.add(x.id)
    for name in OWNED_STATE:
        assert name in mod_stores, f'{name} not initialized in chat_runtime'
    tree = ast.parse(MAIN)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                for x in ast.walk(t):
                    if isinstance(x, ast.Name):
                        assert x.id not in OWNED_STATE, \
                            f'{x.id} must not be assigned at module level in main.py'


def test_state_fields_not_referenced_bare_in_main():
    tree = ast.parse(MAIN)
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            assert node.id not in OWNED_STATE, \
                f'{node.id} still referenced in main.py (state owner moved to chat_runtime)'


def test_moved_functions_are_not_called_at_module_level_in_main():
    """الدوال المنقولة يجب ألا تُستدعى على مستوى الوحدة في main قبل الربط."""
    tree = ast.parse(MAIN)
    moved = set(MOVED)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            continue
        for n in ast.walk(node):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
                assert n.func.id not in moved, \
                    f'main.py calls moved function {n.func.id} at module level before bind'


def test_initialize_contract_is_strict_and_called_at_startup_spot():
    """bind يرفض الناقص والزائد، والتهيئة في نفس موضع كتلة الإقلاع القديمة."""
    import importlib

    module = importlib.import_module('modules.services.chat_runtime')
    assert tuple(module.REQUIRED) == REQUIRED
    sample = {req: object() for req in REQUIRED}
    module.bind(**sample)
    assert set(module.bound()) == set(REQUIRED)
    try:
        module.bind(**sample, not_a_service=1)
    except TypeError:
        pass
    else:
        raise AssertionError('chat_runtime bind must reject extra services')
    partial = {k: v for k, v in sample.items() if k != REQUIRED[0]}
    try:
        module.bind(**partial)
    except TypeError:
        pass
    else:
        raise AssertionError('chat_runtime bind must reject missing services')

    bind_call = MAIN.index('_bind_chat_runtime_services(')
    init_call = MAIN.index('_initialize_chat_runtime()')
    assert 0 < bind_call < init_call, 'main.py must bind chat_runtime before initialize()'
    exec_line = MAIN.index('sys.exit(app.exec())')
    assert init_call < exec_line, 'chat_runtime must be initialized before app.exec()'
    assert 'from modules.services.chat_runtime import (' in MAIN


def test_startup_session_block_moved_verbatim():
    """كتلة إقلاع الجلسات بنصها الحرفي (جلسة جديدة كل تشغيل مع الاحتفاظ بالسجل)."""
    assert "CHAT_DATA['sessions'].append(_startup_session)" in MODULE
    assert "CHAT_DATA['active_id'] = _startup_session['id']" in MODULE
    assert "SessionEventStore(BASE_DIR / 'lok_data' / 'chat_sessions.sqlite3')" in MODULE
    assert "save_json(CHAT_HISTORY_PATH, CHAT_DATA)" in MODULE
    assert "CHAT_EVENT_STORE.sync(CHAT_DATA)" in MODULE
    for line in ("CHAT_DATA['sessions'].append(_startup_session)",
                 "CHAT_DATA['active_id'] = _startup_session['id']",
                 "SessionEventStore(BASE_DIR / 'lok_data' / 'chat_sessions.sqlite3')"):
        assert line not in MAIN, f'bootstrap line still in main.py: {line}'


def test_main_reaches_state_only_through_explicit_keys():
    """main يقرأ الحالة عبر chat_data()/conversation_ref()/attachments_ref() لا بأسماء مجردة."""
    assert 'chat_data()' in MAIN
    assert 'conversation_ref()' in MAIN
    assert 'attachments_ref()' in MAIN
    assert MAIN.count('_bind_ui_bridges(CHAT_DATA=chat_data()') == 1
    assert MAIN.count('reset_attachments()') >= 1
