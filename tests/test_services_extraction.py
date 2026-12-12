# -*- coding: utf-8 -*-
"""عقد استخراج معالجات الأوامر النصية (المرحلة 3، دفعة 4).

يغطي: النقل الحرفي (AST)، عقد الربط الصارم (14 اسمًا)، الربط المتأخر وقت
التنفيذ، بقاء مواضع التثبيت في main، وبقاء الدالتين المعتمدتين على global.
بيئة Linux بلا PySide6 تكفي — الوحدة المستخرجة نقية بلا Qt.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN_SRC = (ROOT / 'main.py').read_text(encoding='utf-8')
COMMANDS_PATH = ROOT / 'modules' / 'services' / 'commands.py'
COMMANDS_SRC = COMMANDS_PATH.read_text(encoding='utf-8')

MOVED_FUNCS = (
    'normalize_arabic_numbers',
    'handle_reminder_command',
    'handle_daily_memory_command',
    'handle_provider_status_command',
    'handle_error_log_command',
    'handle_memory_command',
)
REQUIRED_NAMES = (
    'BASE_DIR', 'DAILY_MEMORY', 'DailyMemoryError', 'LOK', 'MEDIA_STUDY',
    'MODEL_ROUTER', 'PARTIAL_FEATURES', 'active_session', 'delete_memory',
    'get_memory_text', 'proactive', 'read_error_log',
    'refresh_system_prompt', 'save_memory',
)
GLOBAL_BOUND_FUNCS = ('handle_utility_timer_command', 'handle_extended_feature_command')


def _top_level_funcs(src):
    tree = ast.parse(src)
    return {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}


def test_moved_functions_live_in_commands_module_not_main():
    cmd_funcs = _top_level_funcs(COMMANDS_SRC)
    main_funcs = _top_level_funcs(MAIN_SRC)
    for name in MOVED_FUNCS:
        assert name in cmd_funcs, f'{name} missing from commands.py'
        assert name not in main_funcs, f'{name} still defined in main.py'


def test_bind_contract_rejects_missing_and_extra():
    import importlib
    import sys
    for stale in [m for m in list(sys.modules) if m.startswith('modules.services')]:
        del sys.modules[stale]
    commands = importlib.import_module('modules.services.commands')
    full = {name: object() for name in REQUIRED_NAMES}
    commands.bind(**full)
    assert set(commands.bound()) == set(REQUIRED_NAMES)
    try:
        commands.bind(**{k: v for k, v in list(full.items())[:-1]})
    except TypeError as exc:
        assert 'missing' in str(exc)
    else:
        raise AssertionError('bind accepted missing services')
    try:
        commands.bind(**{**full, 'intruder': object()})
    except TypeError as exc:
        assert 'extra' in str(exc)
    else:
        raise AssertionError('bind accepted extra services')


def test_late_binding_resolves_at_call_time():
    import importlib
    import sys
    for stale in [m for m in list(sys.modules) if m.startswith('modules.services')]:
        del sys.modules[stale]
    commands = importlib.import_module('modules.services.commands')
    saved = []
    commands.bind(**{name: object() for name in REQUIRED_NAMES}
                  | {'save_memory': lambda fact: saved.append(fact) or 'حفظت.'})
    assert commands.handle_memory_command('احفظ مفاتيح البيت') == 'حفظت.'
    assert saved == ['مفاتيح البيت']
    assert commands.normalize_arabic_numbers('اعمل ٣ صور') == 'اعمل 3 صور'


def test_main_imports_and_binds_commands_exactly_once():
    assert MAIN_SRC.count('from modules.services.commands import bind as _bind_cmd_services') == 1
    assert MAIN_SRC.count('_bind_cmd_services(') == 1  # استدعاء الربط فقط
    call_start = MAIN_SRC.index('_bind_cmd_services(BASE_DIR=')
    call_end = MAIN_SRC.index(')', call_start)
    call_text = MAIN_SRC[call_start:call_end]
    for name in REQUIRED_NAMES:
        assert f'{name}={name}' in call_text, f'{name} not bound in main.py'


def test_main_call_sites_survive_via_imported_names():
    for name in MOVED_FUNCS:
        assert name in MAIN_SRC, f'{name} not referenced in main.py'


def test_global_state_functions_remain_in_main():
    main_funcs = _top_level_funcs(MAIN_SRC)
    for name in GLOBAL_BOUND_FUNCS:
        assert name in main_funcs, f'{name} must stay in main.py (global state)'
        assert name not in _top_level_funcs(COMMANDS_SRC)
