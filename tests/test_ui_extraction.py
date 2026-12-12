# -*- coding: utf-8 -*-
"""حارس استخراج الواجهات — المرحلة 3 دفعة 2: عناصر الواجهة في modules/ui/widgets.py.

مثل tests/test_workers_extraction.py: يثبت أن العناصر منقولة حرفيًا، أن عقد
الربط صارم، أن main.py لم يعد يعرفها، وأن الربط يحدث قبل حلقة الأحداث.
"""
from __future__ import annotations

import ast
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
MAIN = (BASE / 'main.py').read_text(encoding='utf-8')
UI_SRC = (BASE / 'modules' / 'ui' / 'widgets.py').read_text(encoding='utf-8')

WIDGET_CLASSES = ('ControlHud', 'MessageInput', 'HeroOrbButton', 'QuickCard',
                  'StateBanner')


def _class_names(src: str) -> set:
    return {n.name for n in ast.walk(ast.parse(src))
            if isinstance(n, ast.ClassDef)}


# --- الأسماء والإشارات -----------------------------------------------------------

def test_all_widget_classes_live_in_ui_module():
    names = _class_names(UI_SRC)
    for name in WIDGET_CLASSES:
        assert name in names, f'{name} must live in modules/ui/widgets.py'
    tree = ast.parse(UI_SRC)
    funcs = {n.name for n in ast.walk(tree)
             if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert '_mix_color' in funcs


def test_widget_base_classes_unchanged():
    assert 'class ControlHud(QDialog)' in UI_SRC
    assert 'class MessageInput(QTextEdit)' in UI_SRC
    assert 'class HeroOrbButton(QPushButton)' in UI_SRC
    assert 'class QuickCard(QFrame)' in UI_SRC
    assert 'class StateBanner(QFrame)' in UI_SRC


def test_widget_signals_preserved():
    assert 'send_requested = Signal()' in UI_SRC
    assert 'focus_changed = Signal(bool)' in UI_SRC
    assert 'files_received = Signal(list)' in UI_SRC
    assert "STATES = ('loading', 'empty', 'error', 'success', 'confirm')" in UI_SRC


def test_paste_sink_uses_bound_data_root_not_dunder_file():
    # التكييف المعلن الوحيد: مجلد الصور الملصوقة يمر صراحة من main بنفس القيمة
    assert "folder = data_root / 'lok_data' / 'pasted'" in UI_SRC
    tree = ast.parse(UI_SRC)
    dunder_file = [n for n in ast.walk(tree)
                   if isinstance(n, ast.Name) and n.id == '__file__']
    assert not dunder_file, 'widgets.py must not resolve paths from its own location'
    assert "_bind_ui_services(data_root=Path(__file__).resolve().parent, window=window)" in MAIN


# --- عقد الربط الصارم -------------------------------------------------------------

def _ensure_minimal_qt():
    """ستاب Qt كامل لما يستورده widgets فعليًا — بيئة بلا PySide6/libglib تكفي
    لفحص عقد الربط؛ السلوك المرئي اختبار Windows حقيقي (§10.3)."""
    import sys
    import types
    try:
        from PySide6.QtCore import (QAbstractAnimation, QEasingCurve,  # noqa: F401
                                    QEvent, QObject, QPointF,
                                    QPropertyAnimation, QRectF, Qt, QTimer,
                                    Signal, Slot)
        from PySide6.QtGui import (QColor, QPainter, QPainterPath, QPen,  # noqa: F401
                                   QRadialGradient, QTextCursor)
        from PySide6.QtWidgets import (QDialog, QFrame, QHBoxLayout,  # noqa: F401
                                       QLabel, QPushButton, QTextEdit,
                                       QToolButton, QVBoxLayout)
        return
    except Exception:
        pass
    needed = {
        'PySide6.QtCore': ('QAbstractAnimation', 'QEasingCurve', 'QEvent',
                           'QObject', 'QPointF', 'QPropertyAnimation',
                           'QRectF', 'Qt', 'QThread', 'QTimer', 'Signal', 'Slot'),
        'PySide6.QtGui': ('QColor', 'QPainter', 'QPainterPath', 'QPen',
                          'QRadialGradient', 'QTextCursor'),
        'PySide6.QtWidgets': ('QApplication', 'QCheckBox', 'QComboBox', 'QDialog',
                              'QFrame', 'QHBoxLayout', 'QInputDialog', 'QLabel',
                              'QLineEdit', 'QMenu', 'QMessageBox', 'QPushButton',
                              'QScrollArea', 'QTabWidget', 'QTextBrowser',
                              'QTextEdit', 'QListWidgetItem', 'QToolButton',
                              'QVBoxLayout', 'QWidget'),
    }
    def _qobject_ok(o):
        try:
            o(object())
            return True
        except Exception:
            return False

    def _callable_ok(o):
        try:
            return callable(o(object))
        except Exception:
            return False

    class _Signal:
        def __init__(self, *a, **k):
            self.name = None

        def __set_name__(self, owner, name):
            self.name = name

    def _stub(name):
        return type(name, (), {'__init__': lambda self, *a, **k: None})

    pyside = sys.modules.get('PySide6') or types.ModuleType('PySide6')
    for mod_name, attrs in needed.items():
        mod = sys.modules.get(mod_name) or types.ModuleType(mod_name)
        for attr in attrs:
            have = getattr(mod, attr, None)
            good = have is not None and (
                _qobject_ok(have) if attr == 'QObject'
                else _callable_ok(have) if attr in ('Signal', 'Slot')
                else True)
            if not good:
                if attr == 'Signal':
                    setattr(mod, attr, _Signal)
                elif attr == 'Slot':
                    def _slot(*a, **k):
                        def deco(fn):
                            return fn
                        return deco
                    setattr(mod, attr, _slot)
                elif attr == 'Qt':
                    setattr(mod, attr, types.SimpleNamespace())
                else:
                    setattr(mod, attr, _stub(attr))
        sys.modules[mod_name] = mod
        if '.' in mod_name:
            parent_name, _, leaf = mod_name.rpartition('.')
            setattr(sys.modules.get(parent_name, pyside), leaf, mod)


def test_bind_contract_rejects_missing_and_extra():
    import importlib
    import sys
    _ensure_minimal_qt()
    sys.path.insert(0, str(BASE))
    try:
        for stale in [m for m in list(sys.modules) if m.startswith('modules.ui')]:
            del sys.modules[stale]
        widgets = importlib.import_module('modules.ui.widgets')
        import pytest
        with pytest.raises(TypeError, match='missing'):
            widgets.bind(data_root='x')
        with pytest.raises(TypeError, match='extra'):
            widgets.bind(data_root='x', window=None, surprise=1)
        widgets.bind(data_root='x', window=None)
        assert widgets.bound() == {'data_root': 'x', 'window': None}
        assert widgets.data_root == 'x' and widgets.window is None
    finally:
        sys.path.pop(0)


# --- main.py لم يعد يعرّف العناصر --------------------------------------------------

def test_main_no_longer_defines_widgets():
    names = _class_names(MAIN)
    for name in WIDGET_CLASSES:
        assert name not in names, f'{name} must be imported from modules.ui, not redefined'


def test_main_imports_and_binds_ui_before_workers_bind():
    assert 'from modules.ui.widgets import (ControlHud, HeroOrbButton, MessageInput,' in MAIN
    assert 'from modules.ui.widgets import bind as _bind_ui_services' in MAIN
    bind_ui_pos = MAIN.find('_bind_ui_services(data_root=')
    bind_workers_pos = MAIN.find('_bind_worker_services(')
    assert bind_ui_pos != -1 and bind_workers_pos != -1
    assert bind_ui_pos < bind_workers_pos


def test_ui_bind_happens_before_event_loop():
    assert MAIN.rstrip().endswith('sys.exit(app.exec())')
    bind_pos = MAIN.find('_bind_ui_services(data_root=')
    exec_pos = MAIN.rfind('sys.exit(app.exec())')
    assert 0 < bind_pos < exec_pos


# --- حارس: لا إعادة إسناد للأسماء المربوطة بعد الربط ------------------------------

def test_no_reassignment_of_bound_names_after_bind():
    tree = ast.parse(MAIN)
    lines = MAIN.splitlines()
    bind_line = next(i for i, l in enumerate(lines)
                     if l.startswith('_bind_ui_services('))
    violations = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in ('data_root', 'window'):
                    if node.lineno - 1 > bind_line:
                        violations.append(f'line {node.lineno}: {target.id}')
    assert not violations, f'bound names reassigned after bind: {violations}'


# --- التوافق: re-export عبر __init__ ----------------------------------------------

def test_package_reexports_match_module():
    init_src = (BASE / 'modules' / 'ui' / '__init__.py').read_text(encoding='utf-8')
    for name in (*WIDGET_CLASSES, 'bind', 'bound'):
        assert name in init_src, f'{name} missing from modules/ui/__init__.py'


# ── دفعة 3: الجسور ────────────────────────────────────────────────────────────

BRIDGES_SRC = (BASE / 'modules' / 'ui' / 'bridges.py').read_text(encoding='utf-8')
BRIDGE_CLASSES = ('_SourcesVisibilityFilter', '_IntegrationTestBridge',
                  '_ReminderDeliveryBridge', '_AgentJobCompletionBridge')
BRIDGE_BOUND = ('CHAT_DATA', 'LOK', 'chat', 'proactive', 'window',
                'persist_chats', 'render_message_html', 'scroll_chat_to_end',
                'refresh_chat_list', 'refresh_sources_panel',
                '_deliver_reminder_to_session', 'add_chat_message')


def test_bridge_classes_live_in_bridges_module_not_main():
    bridge_names = _class_names(BRIDGES_SRC)
    main_names = _class_names(MAIN)
    for name in BRIDGE_CLASSES:
        assert name in bridge_names, f'{name} must live in modules/ui/bridges.py'
        assert name not in main_names, f'{name} must not be redefined in main.py'


def test_workspace_parts_moved_to_widgets():
    assert 'class _WorkspaceParts:' in UI_SRC
    assert 'class _WorkspaceParts:' not in MAIN
    assert 'from modules.ui.widgets import _WorkspaceParts' in MAIN


def test_bridges_bind_contract_declaration():
    assert 'REQUIRED = (' in BRIDGES_SRC
    for name in BRIDGE_BOUND:
        assert f"'{name}'" in BRIDGES_SRC.split('REQUIRED = (')[1].split(')')[0] or \
               f'"{name}"' in BRIDGES_SRC, f'{name} must be in bridges REQUIRED'
    assert 'globals()[name] = value' in BRIDGES_SRC


def test_main_imports_and_binds_bridges_before_widgets_bind():
    assert 'from modules.ui.bridges import (_AgentJobCompletionBridge, _IntegrationTestBridge,' in MAIN
    assert 'from modules.ui.bridges import bind as _bind_ui_bridges' in MAIN
    bridges_pos = MAIN.find('_bind_ui_bridges(')
    widgets_pos = MAIN.find('_bind_ui_services(data_root=')
    workers_pos = MAIN.find('_bind_worker_services(')
    assert -1 not in (bridges_pos, widgets_pos, workers_pos)
    assert bridges_pos < widgets_pos < workers_pos
    exec_pos = MAIN.rfind('sys.exit(app.exec())')
    assert 0 < bridges_pos < exec_pos


def test_no_reassignment_of_bridge_bound_names_after_bind():
    tree = ast.parse(MAIN)
    lines = MAIN.splitlines()
    bind_line = next(i for i, l in enumerate(lines)
                     if l.startswith('_bind_ui_bridges('))
    violations = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in BRIDGE_BOUND:
                    if node.lineno - 1 > bind_line:
                        violations.append(f'line {node.lineno}: {target.id}')
    assert not violations, f'bridge-bound names reassigned after bind: {violations}'


def test_bridge_instantiation_sites_remain_in_main():
    assert 'window.installEventFilter(_SourcesVisibilityFilter(window))' in MAIN
    assert '_integration_bridge = _IntegrationTestBridge()' in MAIN
    assert '_REMINDER_DELIVERY_BRIDGE = _ReminderDeliveryBridge(window)' in MAIN
    assert '_AGENT_JOB_COMPLETION_BRIDGE = _AgentJobCompletionBridge(window)' in MAIN
