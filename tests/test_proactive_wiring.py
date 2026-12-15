# -*- coding: utf-8 -*-
"""حراسة توصيل Proactive Core بالتطبيق (المرحلة 1).

تغطي: حقن الناقل/الصلاحيات المركزيين في BackgroundHost (لا ناقلان منفصلان
بلا قصد)، انسياب أحداث المضيف على الناقل المشترك، مرآة TaskBoard على نفس
الناقل، تسجيل المصادر الخمسة بحالة needs_setup صادقة بلا أي اتصال، ولقطة
العرض وتنسيقها بلا Qt. سلوك إشارات Qt الحقيقي يُختبر حيث PySide6 متاح —
الاختبار البصري الكامل يبقى اختبار Windows (§10.3).
"""
import sys
import types
from pathlib import Path

import pytest

from modules.foundation.events import EventBus
from modules.foundation.permissions import PermissionManager
from modules.host.veio_background_host import BackgroundHost
from modules.integration.veio_poll_sources import default_sources, register_into_host
from modules.core.veio_task_board import TaskBoard


def _bridge_module():
    """يستورد جسر اللوحة — بستاب Qt كامل لما تستورده حزمة modules/ui فعليًا
    عند غياب PySide6 (نفس خريطة الأسماء في test_ui_extraction._ensure_minimal_qt)."""
    try:
        import PySide6.QtCore  # noqa: F401
        import PySide6.QtGui  # noqa: F401
        import PySide6.QtWidgets  # noqa: F401
    except Exception:
        needed = {
            'PySide6.QtCore': ('QAbstractAnimation', 'QEasingCurve', 'QEvent',
                               'QObject', 'QPointF', 'QPropertyAnimation',
                               'QRectF', 'Qt', 'QTimer', 'Signal', 'Slot'),
            'PySide6.QtGui': ('QColor', 'QPainter', 'QPainterPath', 'QPen',
                              'QRadialGradient', 'QTextCursor'),
            'PySide6.QtWidgets': ('QDialog', 'QFrame', 'QHBoxLayout', 'QLabel',
                                  'QPushButton', 'QTextEdit', 'QToolButton',
                                  'QVBoxLayout'),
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

            def __get__(self, obj, objtype=None):
                return self

            def connect(self, *a, **k):
                pass

            def emit(self, *a, **k):
                pass

        def _slot(*a, **k):
            def deco(fn):
                return fn
            return deco

        def _stub(name):
            return type(name, (), {'__init__': lambda self, *a, **k: None})

        pyside = sys.modules.get('PySide6') or types.ModuleType('PySide6')
        sys.modules.setdefault('PySide6', pyside)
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
                        setattr(mod, attr, _slot)
                    elif attr == 'Qt':
                        setattr(mod, attr, types.SimpleNamespace(
                            PointingHandCursor=0, AlignTop=0,
                            TextBrowserInteraction=0))
                    else:
                        setattr(mod, attr, _stub(attr))
            sys.modules[mod_name] = mod
            parent_name, _, leaf = mod_name.rpartition('.')
            setattr(sys.modules.get(parent_name, pyside), leaf, mod)
    import modules.ui.taskboard_bridge as bridge
    return bridge


def _make_host(tmp_path: Path, **kwargs) -> BackgroundHost:
    return BackgroundHost(store_dir=tmp_path / 'bg', **kwargs)


def _fake_events_source(events: list[dict]):
    return lambda: list(events)


def test_host_accepts_injected_bus_and_permissions(tmp_path):
    bus = EventBus()
    permissions = PermissionManager()
    host = _make_host(tmp_path, bus=bus, permissions=permissions)
    assert host.bus is bus
    assert host.permissions is permissions


def test_host_without_injection_keeps_private_bus(tmp_path):
    first = _make_host(tmp_path / 'a')
    second = _make_host(tmp_path / 'b')
    assert first.bus is not second.bus
    assert isinstance(first.bus, EventBus)


def test_host_events_flow_on_shared_bus(tmp_path):
    bus = EventBus()
    host = _make_host(tmp_path, bus=bus)
    seen: list[str] = []
    bus.subscribe('proactive.decision', lambda event: seen.append(event.name))
    host.register_poll_source('stub', _fake_events_source([
        {'source': 'stub', 'kind': 'note.new', 'payload': {'text': 'hi'},
         'external_id': 'x1'}]))
    stats = host.poll_once()
    assert seen, 'host must publish its decisions on the injected central bus'
    assert stats['accepted'] == 1


def test_task_board_mirrors_shared_bus_decisions(tmp_path):
    bus = EventBus()
    host = _make_host(tmp_path, bus=bus)
    board = TaskBoard(bus)
    try:
        host.register_poll_source('stub', _fake_events_source([
            {'source': 'stub', 'kind': 'note.new', 'payload': {'text': 'hi'},
             'external_id': 'x1'}]))
        host.poll_once()
        snapshot = board.snapshot()
        assert snapshot['decisions'], 'TaskBoard on the shared bus must mirror decisions'
    finally:
        board.close()


def test_default_sources_wired_into_host_stay_needs_setup(tmp_path):
    bus = EventBus()
    host = _make_host(tmp_path, bus=bus)
    registry = default_sources()
    assert register_into_host(registry, host) == 5
    assert host.poll_sources() == 5
    stats = host.poll_once()
    assert stats['accepted'] == 0
    assert stats['duplicates'] == 0
    report = registry.setup_report()
    assert len(report) == 5
    assert all(row['status'] == 'needs_setup' for row in report)
    assert host.last_poll_stats == stats


def test_build_snapshot_is_headless_and_honest(tmp_path):
    bridge = _bridge_module()
    bus = EventBus()
    host = _make_host(tmp_path, bus=bus)
    board = TaskBoard(bus)
    registry = default_sources()
    try:
        snapshot = bridge.build_snapshot(board, registry, host)
        assert set(snapshot) == {'tasks', 'pending_approvals', 'decisions',
                                 'last_brief', 'counts', 'sources', 'host'}
        assert snapshot['sources'] == registry.setup_report()
        assert snapshot['host']['poll_sources'] == 0
        assert snapshot['tasks'] == []
    finally:
        board.close()


def test_format_snapshot_reports_sources_and_no_fake_content(tmp_path):
    bridge = _bridge_module()
    bus = EventBus()
    host = _make_host(tmp_path, bus=bus)
    board = TaskBoard(bus)
    registry = default_sources()
    try:
        text = bridge.format_snapshot(bridge.build_snapshot(board, registry, host))
        assert 'يحتاج إعدادًا: 5' in text
        assert 'ربط الحسابات مطلوب' in text
        assert 'gmail' in text
        assert 'لا مهام مرآة بعد' in text
    finally:
        board.close()


def test_bridge_requires_exact_service_contract():
    bridge = _bridge_module()
    with pytest.raises(TypeError):
        bridge._require_services(task_board=object())
    with pytest.raises(TypeError):
        bridge._require_services(
            **{name: object() for name in
               ('task_board', 'source_registry', 'background_host', 'LOK')},
            intruder=object())


def test_qt_bridge_emits_snapshot_on_refresh(tmp_path):
    try:
        import PySide6.QtCore as _qc
        if not hasattr(_qc, 'QCoreApplication'):
            pytest.skip('Qt stub only — real signal behavior is a device test')
    except Exception:
        pytest.skip('PySide6 not available')
    bridge = _bridge_module()
    bus = EventBus()
    host = _make_host(tmp_path, bus=bus)
    board = TaskBoard(bus)
    registry = default_sources()

    class _LOK:
        @staticmethod
        def audit(name, data):
            pass

    obj = bridge.TaskBoardBridge(task_board=board, source_registry=registry,
                                 background_host=host, LOK=_LOK, interval_ms=1000)
    received: list[dict] = []
    obj.snapshotReady.connect(received.append)
    try:
        obj.refresh()
        assert len(received) == 1
        assert 'sources' in received[0]
    finally:
        obj.stop()
        board.close()

def test_main_starts_background_host_only_from_owner_opt_in_and_shuts_down_in_order():
    main_source = (Path(__file__).resolve().parents[1] / 'main.py').read_text(encoding='utf-8')
    start = main_source.index('def _start_background_host_runtime():')
    stop = main_source.index('def _shutdown_background_host():', start)
    stop_end = main_source.index('def _set_background_host_enabled', stop)
    startup = main_source[start:stop]
    shutdown = main_source[stop:stop_end]
    assert 'if APP_FOUNDATION is None:' in startup
    assert 'bus=APP_FOUNDATION.bus' in startup
    assert 'permissions=APP_FOUNDATION.permissions' in startup
    assert 'default_sources()' in startup
    assert startup.index('_taskboard_bridge.start()') < startup.index('_background_host.start()')
    assert shutdown.index('_background_host.stop') < shutdown.index('_taskboard_bridge.stop')
    assert shutdown.index('_taskboard_bridge.stop') < shutdown.index('_task_board.close')
    assert "if not stopped:" in shutdown
    assert "app.aboutToQuit.connect(_shutdown_background_host)" in main_source


def test_background_host_toggle_requires_confirmation_and_central_network_permission():
    main_source = (Path(__file__).resolve().parents[1] / 'main.py').read_text(encoding='utf-8')
    start = main_source.index('def _set_background_host_enabled')
    end = main_source.index('_background_host_should_start', start)
    toggle = main_source[start:end]
    assert 'QMessageBox.question' in toggle
    assert '_grant_agent_permission("network", description)' in toggle
    assert '_luna_gate.require("network", description, origin="user")' in toggle
    assert 'PARTIAL_FEATURES.state["background_host_enabled"] = True' in toggle
    assert 'PARTIAL_FEATURES.state["background_host_enabled"] = False' in toggle


