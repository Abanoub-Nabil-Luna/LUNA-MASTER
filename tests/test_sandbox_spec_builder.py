# -*- coding: utf-8 -*-
"""اختبارات بنّاء مواصفات الصندوق — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "features" / "sandbox_spec_builder.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("sandbox_spec_builder", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_build_minimal_wsb_defaults_closed(mod):
    text = mod.build_wsb(mod.SandboxSpec(run_id="run-1"))
    assert text.startswith("<Configuration>")
    assert "<Networking>Disable</Networking>" in text
    assert "<VGpu>Disable</VGpu>" in text
    assert "<ProtectedClient>Enable</ProtectedClient>" in text
    assert "<ReadOnly>true</ReadOnly>" in text or "<MappedFolders>" not in text
    assert text.rstrip().endswith("</Configuration>")


def test_build_wsb_maps_folders_read_only(mod):
    spec = mod.SandboxSpec(run_id="r", host_folders=("C:\\proj\\src",))
    text = mod.build_wsb(spec)
    assert "<HostFolder>C:\\proj\\src</HostFolder>" in text
    assert text.count("<ReadOnly>true</ReadOnly>") == 1


def test_xml_escaping_of_host_paths(mod):
    spec = mod.SandboxSpec(run_id="r", host_folders=("C:\\a&b<c>",))
    text = mod.build_wsb(spec)
    assert "&amp;" in text and "&lt;" in text


def test_relative_paths_rejected(mod):
    with pytest.raises(mod.SpecError):
        mod.SandboxSpec(run_id="r", host_folders=("rel\\path",))


def test_root_share_rejected(mod):
    with pytest.raises(mod.SpecError):
        mod.SandboxSpec(run_id="r", host_folders=("C:\\",))
    with pytest.raises(mod.SpecError):
        mod.SandboxSpec(run_id="r", host_folders=("\\\\server\\share\\..\\x",))


def test_injection_chars_rejected(mod):
    for bad in ("C:\\a&calc", "C:\\a|b", "C:\\a>b", "C:\\%temp%"):
        with pytest.raises(mod.SpecError):
            mod.SandboxSpec(run_id="r", host_folders=(bad,))


def test_logon_command_allowlist(mod):
    with pytest.raises(mod.SpecError):
        mod.SandboxSpec(run_id="r", logon_command="powershell -nop")
    for allowed in mod._ALLOWED_COMMANDS:
        mod.SandboxSpec(run_id="r", logon_command=allowed)


def test_memory_and_timeout_bounds(mod):
    with pytest.raises(mod.SpecError):
        mod.SandboxSpec(run_id="r", memory_mb=512)
    with pytest.raises(mod.SpecError):
        mod.SandboxSpec(run_id="r", timeout_seconds=10)
    mod.SandboxSpec(run_id="r", timeout_seconds=3600)
    with pytest.raises(mod.SpecError):
        mod.SandboxSpec(run_id="   ")


def test_unc_paths_accepted(mod):
    spec = mod.SandboxSpec(run_id="r", host_folders=("\\\\nas\\share\\repo",))
    text = mod.build_wsb(spec)
    assert "<HostFolder>" in text


def test_summarize_reports_safety_flags(mod):
    summary = mod.summarize_spec(mod.SandboxSpec(run_id="r", host_folders=("C:\\x",)))
    assert summary["read_only_only"] is True
    assert summary["network_disabled"] is True
    assert summary["mapped_folders"] == 1
