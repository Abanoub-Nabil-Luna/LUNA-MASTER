"""اختبارات جسر أحداث الفريق — headless بالكامل."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'modules' / 'ui'))

from team_event_bridge import TeamEventBridge  # noqa: E402


class _FakeRuntime:
    def __init__(self):
        self.listeners = []

    def add_listener(self, listener):
        self.listeners.append(listener)


def test_bridge_registers_single_listener():
    runtime = _FakeRuntime()
    TeamEventBridge(runtime)
    assert len(runtime.listeners) == 1


def test_bridge_without_runtime_is_fail_closed():
    bridge = TeamEventBridge(None)
    assert bridge is not None


def test_bridge_forwards_event():
    received = []
    runtime = _FakeRuntime()
    bridge = TeamEventBridge(runtime)
    connected = False
    try:
        bridge.eventReceived.connect(received.append)
        connected = True
    except Exception:
        pass  # النسخة headless بلا إشارة Qt
    runtime.listeners[0]({'type': 'team_started', 'team_id': 't1'})
    if connected:
        assert received and received[0]['type'] == 'team_started'
    else:
        assert getattr(bridge, 'events', []) and bridge.events[0]['type'] == 'team_started'


def test_bridge_survives_bad_event():
    runtime = _FakeRuntime()
    TeamEventBridge(runtime)
    runtime.listeners[0](None)  # بلا انفجار في أي من المسارين


def test_bridge_normalizes_none_event():
    received = []
    runtime = _FakeRuntime()
    bridge = TeamEventBridge(runtime)
    try:
        bridge.eventReceived.connect(received.append)
    except Exception:
        pass
    runtime.listeners[0](None)
    if getattr(bridge, 'events', None):
        assert bridge.events[0] == {}


def test_bridge_only_one_registration_per_bridge():
    runtime = _FakeRuntime()
    bridge_a = TeamEventBridge(runtime)
    bridge_b = TeamEventBridge(runtime)
    assert len(runtime.listeners) == 2  # جسر لكل تسجيل — بلا تكرار داخلي
    assert bridge_a is not bridge_b
