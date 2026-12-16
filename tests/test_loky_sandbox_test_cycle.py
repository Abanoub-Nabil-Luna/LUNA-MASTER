# -*- coding: utf-8 -*-
"""اختبارات دورة patch→build→test المعزولة داخل Windows Sandbox — نظام #1."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "modules" / "core"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from modules.core.features.loky_sandbox_test_cycle import (
    SandboxTestCycleError,
    build_compile_command,
    build_pytest_command,
    plan_sandbox_test_cycle,
    run_sandbox_test_cycle,
)


class StubSandbox:
    """بديل متوافق بprepare/collect_result/status لاختبار التنسيق بلا Windows."""

    def __init__(self, results=None, available=True):
        self.commands = []
        self.results = results or {}
        self.available = available

    def status(self):
        return {"available": self.available, "note": "stub"}

    def prepare(self, workspace, command):
        self.commands.append((workspace, command))
        return {"session_id": "s" + str(len(self.commands))}

    def collect_result(self, session_id):
        return self.results.get(session_id, {"ok": True, "output": "stub"})


def _make_project(tmp_path):
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    (pkg / "mod.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_mod.py").write_text(
        "from pkg.mod import add\n\ndef test_add():\n    assert add(1, 2) == 3\n", encoding="utf-8")
    return tmp_path, pkg


def test_plan_documents_isolation_and_validates_commands():
    plan = plan_sandbox_test_cycle(["pkg/mod.py"], ["tests/test_mod.py"], pytest_args=["-x"])
    assert plan["status"] == "planned"
    assert [s["name"] for s in plan["steps"]] == ["build", "test"]
    assert "pytest tests/test_mod.py" in plan["steps"][1]["command"]
    assert plan["isolation"]["workspace_input"] == "read-only snapshot"
    assert plan["isolation"]["network"].startswith("disabled")


def test_command_builders_reject_shell_metacharacters():
    with pytest.raises(SandboxTestCycleError):
        build_pytest_command("python", ["tests/a.py; rm -rf /"])
    with pytest.raises(SandboxTestCycleError):
        build_compile_command("python", ["pkg/a.py", "../escape.py"])
    with pytest.raises(SandboxTestCycleError):
        build_pytest_command("powershell", ["tests/a.py"])
    with pytest.raises(SandboxTestCycleError):
        build_compile_command("python", [])


def test_run_without_enable_documents_but_never_executes_on_host(tmp_path):
    project, _pkg = _make_project(tmp_path)
    stub = StubSandbox()
    result = run_sandbox_test_cycle(project, stub, changed_files=["pkg/mod.py"],
                                    test_paths=["tests/test_mod.py"], enabled=False)
    assert result["status"] == "not_run"
    assert all(s["status"] == "sandbox_unavailable" for s in result["steps"])
    assert stub.commands == []  # لا تنفيذ إطلاقًا
    assert result["plan_commands"], "الأوامر الموثقة تبقى موجودة في الخطة"


def test_patch_step_requires_authorize_and_applies_via_loky_patch(tmp_path):
    project, pkg = _make_project(tmp_path)
    patch_text = (
        "--- a/pkg/mod.py\n+++ b/pkg/mod.py\n@@ -1,2 +1,3 @@\n def add(a, b):\n-    return a + b\n+    return a + b  # patched\n"
    )
    result = run_sandbox_test_cycle(project, StubSandbox(), patch={"relative_path": "pkg/mod.py", "patch_text": patch_text},
                                    test_paths=["tests/test_mod.py"], enabled=False)
    patch_step = result["steps"][0]
    assert patch_step["name"] == "patch"
    assert "authorize" in patch_step["detail"]["error"]
    assert "# patched" not in (pkg / "mod.py").read_text(encoding="utf-8")

    def authorize():
        return None

    result2 = run_sandbox_test_cycle(project, StubSandbox(), patch={"relative_path": "pkg/mod.py", "patch_text": patch_text},
                                     enabled=False, authorize=authorize)
    assert result2["steps"][0]["status"] == "ok"
    assert "# patched" in (pkg / "mod.py").read_text(encoding="utf-8")
    backup = project / result2["steps"][0]["detail"]["applied"]["backup"]
    assert backup.exists(), "النسخة الاحتياطية واجبة قبل أي كتابة"


def test_full_cycle_runs_build_and_test_in_guest_stub(tmp_path):
    project, _pkg = _make_project(tmp_path)

    def authorize():
        return None

    stub = StubSandbox(results={"s2": {"ok": False, "output": "1 failed"}})
    result = run_sandbox_test_cycle(
        project, stub, changed_files=["pkg/mod.py"], test_paths=["tests/test_mod.py"],
        enabled=True, authorize=authorize,
    )
    assert [s["name"] for s in result["steps"]] == ["build", "test"]
    assert result["status"] == "failed"
    assert len(stub.commands) == 2
    workspace_used, build_cmd = stub.commands[0]
    assert str(project) in workspace_used
    assert build_cmd.startswith("python -m compileall")
    _ws2, test_cmd = stub.commands[1]
    assert "pytest tests/test_mod.py" in test_cmd
    assert result["steps"][1]["status"] == "failed"
    assert result["steps"][1]["detail"]["collected"]["output"] == "1 failed"


def test_run_marks_sandbox_unavailable_when_status_unavailable(tmp_path):
    project, _pkg = _make_project(tmp_path)
    stub = StubSandbox(available=False)
    result = run_sandbox_test_cycle(project, stub, changed_files=["pkg/mod.py"],
                                    test_paths=["tests/test_mod.py"], enabled=True)
    assert result["status"] == "not_run"
    assert all(s["status"] == "sandbox_unavailable" for s in result["steps"])
    assert stub.commands == []
