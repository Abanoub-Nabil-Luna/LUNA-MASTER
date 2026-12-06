# -*- coding: utf-8 -*-
"""حراسة سلامة الإصدار والحزمة: مصدر إصدار واحد، حزم VERSION، فحص الجهاز، وبصمة SHA256 في CI."""
from __future__ import annotations

import ast
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent



def test_pyinstaller_spec_is_valid_python_and_defines_skill_data():
    spec_path = BASE / "VEIO.spec"
    spec = spec_path.read_text(encoding="utf-8")
    ast.parse(spec, filename=str(spec_path))
    assert "skill_datas = [" in spec
    assert "*skill_datas" in spec


def test_pyinstaller_spec_collects_dynamic_optional_adapters():
    spec = (BASE / "VEIO.spec").read_text(encoding="utf-8")
    for name in (
        "loky_qwencleo",
        "loky_browser_agent",
        "loky_windows_uia",
        "RealtimeSTT",
        "qwencleo_asr",
        "voicetut_tts",
        "openwakeword",
    ):
        assert name in spec, name

def test_version_file_exists_and_valid():
    text = (BASE / "VERSION").read_text(encoding="utf-8").strip()
    assert re.fullmatch(r"\d+\.\d+\.\d+(?:-[A-Za-z0-9.]+)?", text), text


def test_version_matches_version_info():
    version = (BASE / "VERSION").read_text(encoding="utf-8").strip()
    info = (BASE / "VERSION_INFO_AR.txt").read_text(encoding="utf-8")
    assert f"Version: {version}" in info


def test_spec_bundles_version_and_device_check():
    spec = (BASE / "VEIO.spec").read_text(encoding="utf-8")
    for name in ("VERSION", "VERSION_INFO_AR.txt", "check_device_requirements.ps1"):
        assert name in spec, name


def test_device_requirements_script_has_minimums():
    script = (BASE / "packaging/windows/check_device_requirements.ps1").read_text(encoding="utf-8")
    assert "MinRamGB" in script and "MinFreeDiskGB" in script
    assert "Win32_OperatingSystem" in script


def test_ci_builds_checksum_and_verifies_zip():
    workflow = (BASE / ".github/workflows/windows-build.yml").read_text(encoding="utf-8")
    assert "Get-FileHash" in workflow and "SHA256" in workflow
    assert "Expand-Archive" in workflow
    assert "VEIO-Windows-x64.zip.sha256" in workflow


def test_changelog_leads_with_current_version():
    version = (BASE / "VERSION").read_text(encoding="utf-8").strip()
    changelog = (BASE / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"[{version}]" in changelog, f"CHANGELOG must document {version}"
