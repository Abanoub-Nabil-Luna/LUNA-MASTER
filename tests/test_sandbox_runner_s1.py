# -*- coding: utf-8 -*-
"""اختبارات مولّد إطار Windows Sandbox — نظام #1 (patch→build→test معزول).

تثبت: مسارات مضيف آمنة (رفض '..' وreparse عبر path_safety)، مجلدان
معيّنان فقط، أمر دخول مقيّد يشغّل run_tests.ps1، قنوات التسريب مقفلة،
وcheck_wsb يرفض الإعدادات الفضفاضة. بلا شبكة ولا Sandbox حقيقي.

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب) —
أوامر التشغيل على Windows بعد الدمج:
    python -m pytest tests/test_sandbox_runner_s1.py -v
"""
from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts" / "windows_sandbox"))
import sandbox_runner as sr  # noqa: E402


def test_build_wsb_maps_exactly_repo_and_results(tmp_path):
    repo = tmp_path / "repo"
    (repo / "scripts" / "windows_sandbox").mkdir(parents=True)
    xml_text = sr.build_wsb(repo, tmp_path / "results")
    root = ET.fromstring(xml_text)
    folders = root.findall("./MappedFolders/MappedFolder")
    assert len(folders) == 2
    assert all(node.findtext("ReadOnly") == "false" for node in folders)


def test_logon_command_runs_driver_with_quoted_paths(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    command = sr.build_logon_command(repo, tmp_path / "results")
    assert "powershell.exe" in command and "-NoProfile" in command
    assert "ExecutionPolicy Bypass" in command
    assert "run_tests.ps1" in command
    assert "WDAGUtilityAccount/Desktop/repo" in command
    assert command.count('"') % 2 == 0  # اقتباسات متزنة


def test_rejects_parent_traversal_and_missing_paths(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    with pytest.raises(sr.SandboxConfigError):
        sr.validate_host_path(repo / ".." / "elsewhere")
    with pytest.raises(sr.SandboxConfigError):
        sr.validate_host_path(tmp_path / "ghost")


def test_channels_are_locked_in_generated_wsb(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    xml_text = sr.build_wsb(repo, tmp_path / "results")
    summary = sr.check_wsb(xml_text)
    assert summary["channels_locked"] == [
        "AudioInput", "ClipboardRedirection", "PrinterRedirection", "VideoInput",
    ]
    assert len(summary["mapped_folders"]) == 2


def test_check_wsb_rejects_loose_configuration():
    loose = (
        "<Configuration><MappedFolders><MappedFolder>"
        "<HostFolder>C:/x</HostFolder></MappedFolder></MappedFolders>"
        "<ClipboardRedirection>true</ClipboardRedirection></Configuration>"
    )
    with pytest.raises(sr.SandboxConfigError):
        sr.check_wsb(loose)
    with pytest.raises(sr.SandboxConfigError):
        sr.check_wsb("<NotSandbox/>")


def test_sandbox_path_naming_uses_folder_name(tmp_path):
    assert sr.sandbox_path_for(tmp_path / "repo") == "C:/Users/WDAGUtilityAccount/Desktop/repo"
    assert sr.sandbox_path_for(tmp_path / "results") == "C:/Users/WDAGUtilityAccount/Desktop/results"
