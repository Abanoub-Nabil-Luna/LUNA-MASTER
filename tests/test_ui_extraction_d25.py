# -*- coding: utf-8 -*-
"""حرس استخراج دفعة 25: مواضع الإعدادات وأفعال التحسين والصفحات وحالة النوافذ وأغلفة النماذج.

مثل tests/test_ui_extraction_d24.py: يثبت أن الدوال منقولة حرفيًا إلى وحداتها،
أن عقود الربط صارمة، أن main.py لم يعد يعرّفها، وأن الربط يحدث قبل حلقة الأحداث.
"""
from __future__ import annotations

import ast
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
MAIN = (BASE / 'main.py').read_text(encoding='utf-8')

MODULES = {
    'ui/settings_slots': (
        'settings_accent_changed', 'settings_arabic_align_changed',
        'settings_avatar_performance_changed', 'settings_font_changed',
        'settings_memory_auto_changed', 'settings_privacy_changed',
        'settings_provider_changed', 'settings_screen_local_changed',
        'settings_theme_changed', 'settings_virtual_props_changed',
        'settings_voice_choice_changed', 'settings_voice_reply_changed',
        'settings_wake_changed', '_save_persona_calibration',
        'reset_luna_personality', 'voice_reply_toggled',
        'dashboard_privacy_toggled', 'dashboard_wake_toggled',
        '_voice_page_wake_changed', 'choose_voicetut_model_folder',
        'preview_luna_voice', 'save_agent_monitor',
        '_save_avatar_companion_topmost',
    ),
    'ui/improvement_actions': (
        'finish_accept_all', 'on_project_scan_completed',
        'start_project_scan', 'create_project_sandbox',
    ),
    'ui/page_actions': (
        'add_files_from_page', 'add_memory_from_page', 'attach_study_source',
        'submit_study_query', '_send_from_home', '_top_search_submitted',
        'handle_chat_link', 'message_at', 'flash_hint', 'tick_typing',
        'run_action', 'set_capability', 'toggle_dashboard_context',
        'update_download_monitor', 'cleanup_audio_files',
        '_toggle_window_maximized', '_provider_icon', 'learning_finished',
    ),
    'ui/windows_status': (
        '_list_windows_for_settings', '_windows_ui_status_for_settings',
    ),
    'services/llm_wrappers': (
        '_thinking_llm', 'web_llm', 'study_llm',
        '_verifier_router_factory', '_mobile_system_prompt',
    ),
}
FEATURE_CENTERS_ADDED = ('open_group_four_center', 'open_group_five_center')


def _module_src(rel: str) -> str:
    return (BASE / 'modules' / (rel + '.py')).read_text(encoding='utf-8')


def _top_level_funcs(src: str) -> set:
    tree = ast.parse(src)
    return {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}


def test_moved_functions_live_in_modules_not_main():
    main_funcs = _top_level_funcs(MAIN)
    for rel, funcs in MODULES.items():
        mod_funcs = _top_level_funcs(_module_src(rel))
        for func in funcs:
            assert func in mod_funcs, f'{func} missing from modules/{rel}.py'
            assert func not in main_funcs, f'{func} still defined in main.py'
    fc_funcs = _top_level_funcs(_module_src('ui/feature_centers'))
    main_funcs = _top_level_funcs(MAIN)
    for func in FEATURE_CENTERS_ADDED:
        assert func in fc_funcs, f'{func} missing from modules/ui/feature_centers.py'
        assert func not in main_funcs, f'{func} still defined in main.py'


def test_imports_are_real_not_bare_names():
    for rel in MODULES:
        tree = ast.parse(_module_src(rel))
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef,
                                 ast.ClassDef, ast.If, ast.Assign, ast.AnnAssign,
                                 ast.AugAssign, ast.Try, ast.With)):
                continue
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                continue
            raise AssertionError(
                f'{rel}: top-level statement is neither import nor definition: '
                f'{ast.dump(node)[:120]}')


def _install_dynamic_qt_stub():
    """ستاب Qt ديناميكي: أي اسم مستورد يُستوفى بغلاف فارغ — يكفي لفحص عقود
    الربط فقط (السلوك المرئي اختبار Windows حقيقي)."""
    import sys
    import types
    for stale in [m for m in list(sys.modules) if m == 'PySide6' or m.startswith('PySide6.')]:
        del sys.modules[stale]

    def _dyn_attr(attr):
        if attr in ('Signal',):
            class _SignalInstance:
                def connect(self, *a, **k):
                    pass

                def emit(self, *a, **k):
                    pass

            def _signal(*a, **k):
                return _SignalInstance()
            return _signal
        if attr in ('Slot',):
            def _slot(*a, **k):
                def deco(fn):
                    return fn
                return deco
            return _slot
        if attr == 'Qt':
            return types.SimpleNamespace()
        if attr == 'QThread':
            # خيط وهمي كافٍ لعمال الخلفية: بلا هذه التواقيع تنكسر اختبارات
            # لاحقة تعيد استخدام الوحدات المستوردة تحت هذا البديل.
            class _QThread:
                def __init__(self, *a, **k):
                    self._interrupted = False

                def isInterruptionRequested(self):
                    return self._interrupted

                def requestInterruption(self):
                    self._interrupted = True
            return _QThread
        return type(attr, (), {'__init__': lambda self, *a, **k: None})

    pyside = types.ModuleType('PySide6')
    pyside.__getattr__ = _dyn_attr
    sys.modules['PySide6'] = pyside
    for sub in ('QtCore', 'QtGui', 'QtWidgets', 'QtMultimedia'):
        mod = types.ModuleType('PySide6.' + sub)
        mod.__getattr__ = _dyn_attr
        sys.modules['PySide6.' + sub] = mod
        setattr(pyside, sub, mod)


def test_bind_contract_rejects_missing_and_extra():
    import sys
    _install_dynamic_qt_stub()
    import importlib
    for rel, funcs in MODULES.items():
        full = 'modules.' + rel.replace('/', '.')
        for stale in [m for m in list(sys.modules) if m == full]:
            del sys.modules[stale]
        module = importlib.import_module(full)
        required = getattr(module, 'REQUIRED')
        sample = {req: object() for req in required}
        module.bind(**sample)
        assert set(module.bound()) == set(required)
        try:
            module.bind(**sample, not_a_service=1)
        except TypeError:
            pass
        else:
            raise AssertionError(f'{rel}: bind must reject extra services')
        partial = {k: v for k, v in sample.items() if k != required[0]}
        try:
            module.bind(**partial)
        except TypeError:
            pass
        else:
            raise AssertionError(f'{rel}: bind must reject missing services')


def test_main_aliases_every_moved_name_before_event_loop():
    exec_line = MAIN.index('sys.exit(app.exec())')
    for rel, funcs in MODULES.items():
        mod = 'modules.' + rel.replace('/', '.')
        assert f'from {mod} import (' in MAIN, f'main.py: missing alias import from {mod}'
        for func in funcs:
            call = MAIN.index(f'from {mod} import (')
            block = MAIN[call:MAIN.index(')', call)]
            assert func in block, f'main.py: {func} not alias-imported from {mod}'
        bind_name = f'_bind_{rel.rsplit("/", 1)[1]}_services('
        assert bind_name in MAIN, f'main.py: missing {bind_name} call site'
        assert MAIN.index(bind_name) < exec_line, f'{rel} binding must happen before app.exec()'
    for func in FEATURE_CENTERS_ADDED:
        assert func in MAIN, f'main.py: {func} not alias-imported from feature_centers'


def test_moved_functions_are_not_called_at_module_level_in_main():
    """الدوال المنقولة يجب ألا تُستدعى على مستوى الوحدة في main — الربط يحدث متأخرًا."""
    tree = ast.parse(MAIN)
    moved = {f for funcs in MODULES.values() for f in funcs} | set(FEATURE_CENTERS_ADDED)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            continue
        for n in ast.walk(node):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
                assert n.func.id not in moved, \
                    f'main.py calls moved function {n.func.id} at module level before bind'
