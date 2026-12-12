# -*- coding: utf-8 -*-
"""حرس استخراج واجهات دفعة 24: قوائم الدراسة ومراكز الميزات والتكاملات وصفحة الذاكرة الدلالية.

مثل tests/test_ui_extraction.py وtests/test_agent_tools_extraction.py: يثبت أن الدوال
منقولة حرفيًا إلى modules/ui/، أن عقود الربط صارمة (رفض الناقص والزائد)، وأن main.py
لم يعد يعرّفها، وأن الربط يحدث في main قبل حلقة الأحداث.
"""
from __future__ import annotations

import ast
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
MAIN = (BASE / 'main.py').read_text(encoding='utf-8')

MODULES = {
    'study_menu': (
        'show_study_tools_menu',
        'show_study_focus_timer',
        'open_study_tools_from_page',
    ),
    'feature_centers': (
        'open_group_two_center',
        'open_group_three_center',
        'open_group_six_center',
        'open_group_seven_center',
        'open_group_eight_center',
        'open_features_center',
    ),
    'integrations_center': (
        'open_integrations_center',
        '_confirm_plugin_execution',
    ),
    'semantic_memory_page': (
        'refresh_semantic_memory_page',
    ),
}


def _top_level_funcs(src: str) -> set:
    tree = ast.parse(src)
    return {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}


def _module_src(name: str) -> str:
    return (BASE / 'modules' / 'ui' / (name + '.py')).read_text(encoding='utf-8')


# --- النقل الحرفي ---------------------------------------------------------------

def test_moved_functions_live_in_ui_modules_not_main():
    main_funcs = _top_level_funcs(MAIN)
    for name, funcs in MODULES.items():
        mod_funcs = _top_level_funcs(_module_src(name))
        for func in funcs:
            assert func in mod_funcs, f'{func} missing from modules/ui/{name}.py'
            assert func not in main_funcs, f'{func} still defined in main.py'


def test_bind_contract_shape_in_every_module():
    for name in MODULES:
        src = _module_src(name)
        assert 'REQUIRED = (' in src, f'{name}: REQUIRED tuple missing'
        assert 'def bind(**services) -> None:' in src, f'{name}: strict bind missing'
        assert "bind: missing={missing} extra={extra}')" in src, f'{name}: bind must fail-closed'
        assert 'def bound() -> dict:' in src, f'{name}: bound() missing'


def test_imports_are_real_not_bare_names():
    for name in MODULES:
        tree = ast.parse(_module_src(name))
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef,
                                 ast.ClassDef, ast.If, ast.Assign, ast.AnnAssign,
                                 ast.AugAssign, ast.Try, ast.With)):
                continue
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                continue
            raise AssertionError(
                f'{name}: top-level statement is neither import nor definition: '
                f'{ast.dump(node)[:120]}')


# --- عقود الربط وقت التشغيل -------------------------------------------------------

def test_bind_rejects_missing_and_extra():
    import sys
    from test_ui_extraction import _ensure_minimal_qt
    # اختبارات أخرى قد تزرع ستاب Qt ناقصًا (QtCore كامل وQtWidgets بثلاثة أسماء)،
    # ما يجعل _ensure_minimal_qt يرجع مبكرًا — نفرغ الستاب ونعيد بناءه كاملًا.
    for stale in [m for m in list(sys.modules) if m == 'PySide6' or m.startswith('PySide6.')]:
        del sys.modules[stale]
    _ensure_minimal_qt()
    import importlib
    for name in MODULES:
        full = f'modules.ui.{name}'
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
            raise AssertionError(f'{name}: bind must reject extra services')
        partial = {k: v for k, v in sample.items() if k != required[0]}
        try:
            module.bind(**partial)
        except TypeError:
            pass
        else:
            raise AssertionError(f'{name}: bind must reject missing services')


# --- الربط في main قبل حلقة الأحداث ----------------------------------------------

def test_main_binds_every_module_before_event_loop():
    exec_line = MAIN.index('sys.exit(app.exec())')
    for name in MODULES:
        bind_import = f'from modules.ui.{name} import bind as _bind_{name}_services'
        assert bind_import in MAIN, f'main.py: missing {bind_import}'
        call = f'_bind_{name}_services('
        assert call in MAIN, f'main.py: missing {call} call site'
        assert MAIN.index(bind_import) < exec_line
        assert MAIN.index(call) < exec_line, f'{name} binding must happen before app.exec()'
