"""اختبارات نظام #52: أوامر مركز القيادة كأدوات موحدة في ToolRegistry."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "modules" / "core"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import loky_group4 as g4mod  # shim → modules.core.features.loky_group4
from veio_tool_registry import ToolRegistry


class FakeGate:
    def __init__(self):
        self.calls = []

    def require(self, name, description):
        self.calls.append((name, description))
        return "approval-token-1"


def _svc(tmp_path):
    return g4mod.GroupFourServices(tmp_path)


def _registered(tmp_path):
    svc = _svc(tmp_path)
    registry = ToolRegistry()
    names = svc.register_command_center_tools(registry, scope="group4")
    return svc, registry, names


def test_specs_cover_command_center_surface():
    names = [s["name"] for s in g4mod.COMMAND_CENTER_TOOL_SPECS]
    assert len(names) == 10 and len(set(names)) == len(names)
    assert "group4.command_center_status" in names and "group4.add_event_rule" in names
    risky = {s["name"] for s in g4mod.COMMAND_CENTER_TOOL_SPECS if s["risk"] != "read"}
    assert risky == {"group4.add_event_rule", "group4.save_task_checkpoint"}


def test_register_and_execute_read_tool(tmp_path):
    svc, registry, names = _registered(tmp_path)
    assert "group4.context_snapshot" in names
    result = registry.execute("group4.context_snapshot", {"topic": "قبول"}, scope="group4")
    assert isinstance(result, dict) and result["topic"] == "قبول"
    status = registry.execute("group4.command_center_status", {}, scope="group4")
    assert status["project"] == tmp_path.name


def test_diagnose_via_registry_requires_text(tmp_path):
    svc, registry, _names = _registered(tmp_path)
    out = registry.execute("group4.diagnose", {"text": "ModuleNotFoundError: No module named psutil"}, scope="group4")
    assert "مكتبة أو وحدة غير مثبتة/غير متاحة" in out["possible_causes"]
    try:
        registry.execute("group4.diagnose", {}, scope="group4")
    except Exception as exc:
        assert "required" in str(exc) or "ToolRegistry" in type(exc).__name__
    else:
        raise AssertionError("diagnose بدون text يجب أن يرفض بالمخطط")


def test_write_tool_requires_gate(tmp_path):
    svc, registry, _names = _registered(tmp_path)
    try:
        svc.dispatch_command_center_tool("group4.add_event_rule",
                                         {"name": "ق1", "event": "تم", "action": "hud.toast"},
                                         tool_registry=registry, gate=None, scope="group4")
    except RuntimeError as exc:
        assert "بوابة موافقات" in str(exc)
    else:
        raise AssertionError("أداة كتابة بلا بوابة يجب أن تُرفض")


def test_write_tool_with_gate_executes_and_persists(tmp_path):
    svc, registry, _names = _registered(tmp_path)
    gate = FakeGate()
    out = svc.command_center_dispatch("group4.add_event_rule",
                                      {"name": "قبول", "event": "جاهز", "action": "hud.toast"}, gate=gate)
    assert out["approval"] == "approval-token-1" and out["risk"] == "write"
    assert out["result"]["name"] == "قبول"
    assert gate.calls and gate.calls[0][0] == "group4.add_event_rule"
    rules = g4mod.GroupFourServices(tmp_path).event_rules()
    assert any(r["name"] == "قبول" for r in rules)


def test_convenience_dispatch_builds_internal_registry(tmp_path):
    svc = _svc(tmp_path)
    out = svc.command_center_dispatch("group4.task_recovery_snapshot", {}, gate=None)
    assert out["tool"] == "group4.task_recovery_snapshot" and out["result"] == []
    assert svc._ensure_tool_registry() is svc._command_registry
