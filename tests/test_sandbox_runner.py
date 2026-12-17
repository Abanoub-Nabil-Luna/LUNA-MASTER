# -*- coding: utf-8 -*-
"""اختبارات مشغّل الساندبوكس — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "features" / "sandbox_runner.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("sandbox_runner", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SAFE_CODE = "x = 1 + 1\nprint(x)"


def test_valid_plan_ok_with_commands(mod):
    result = mod.plan_sandbox_run(SAFE_CODE, "sandbox/main.py")
    assert result.status == "ok" and result.reasons == ()
    assert result.commands[0] == "python sandbox/main.py"
    assert "ms=10000" in result.commands[1]


def test_entry_rules(mod):
    cases = [
        ("", "E_ENTRY_MISSING"),
        ("main.py", "E_ENTRY_FORBIDDEN"),
        ("src/main.py", "E_ENTRY_FORBIDDEN"),
        ("/abs/main.py", "E_ENTRY_FORBIDDEN"),
        ("sandbox/../main.py", "E_ENTRY_FORBIDDEN"),
        ("sandbox/main.txt", "E_ENTRY_FORBIDDEN"),
    ]
    for entry, code in cases:
        result = mod.plan_sandbox_run(SAFE_CODE, entry)
        assert result.status == "denied", entry
        assert any(reason.startswith(code) for reason in result.reasons), entry


def test_budget_rules(mod):
    for budget_ms, budget_mb in ((50, 256), (100_000, 256), (10_000, 8), (10_000, 4_000)):
        result = mod.plan_sandbox_run(SAFE_CODE, "sandbox/main.py", budget_ms, budget_mb)
        assert result.status == "denied"
        assert all(reason.startswith("E_BUDGET") for reason in result.reasons)
    for bad in (("نص", 256), (10_000, "نص"), (True, 256)):
        result = mod.plan_sandbox_run(SAFE_CODE, "sandbox/main.py", bad[0], bad[1])
        assert result.status == "denied"


def test_blacklist_patterns_detected(mod):
    result = mod.plan_sandbox_run("import os\nimport socket\nopen('f')", "sandbox/main.py")
    assert result.status == "denied"
    codes = list(result.reasons)
    assert len(codes) == 3
    assert any("import os" in reason for reason in codes)
    assert any("import socket" in reason for reason in codes)
    assert any("open(" in reason for reason in codes)


def test_eval_exec_import_blocked(mod):
    for snippet in ("eval('1')", "exec('x')", "__import__('os')"):
        result = mod.plan_sandbox_run(snippet, "sandbox/main.py")
        assert result.status == "denied" and len(result.reasons) == 1


def test_denied_has_no_commands(mod):
    result = mod.plan_sandbox_run("import subprocess", "sandbox/main.py")
    assert result.commands == ()
    assert result.to_dict()["commands"] == []


def test_code_required(mod):
    with pytest.raises(mod.SandboxPolicyError):
        mod.plan_sandbox_run("", "sandbox/main.py")
    with pytest.raises(mod.SandboxPolicyError):
        mod.plan_sandbox_run("   ", "sandbox/main.py")
    with pytest.raises(mod.SandboxPolicyError):
        mod.plan_sandbox_run(None, "sandbox/main.py")


def test_multiple_reasons_accumulate(mod):
    result = mod.plan_sandbox_run("import os", "outside.py", budget_ms=1, budget_mb=1)
    assert result.status == "denied"
    assert len(result.reasons) == 3
    assert {reason.split(":")[0] for reason in result.reasons} == {"E_BUDGET", "E_ENTRY_FORBIDDEN", "E_BLACKLIST"}
