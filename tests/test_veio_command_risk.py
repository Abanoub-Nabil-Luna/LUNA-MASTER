# -*- coding: utf-8 -*-
"""Tests for VEIO command-risk classification."""
from __future__ import annotations

from modules.core.safety.veio_command_risk import classify_command


def test_read_only_command_is_safe_but_still_requires_central_approval():
    result = classify_command("Get-Process")
    assert result["level"] == "safe"
    assert result["blocked"] is False
    assert result["requires_confirmation"] is True


def test_format_drive_is_critical_and_blocked():
    result = classify_command("format E:")
    assert result["level"] == "critical"
    assert result["blocked"] is True


def test_hklm_registry_delete_is_blocked():
    result = classify_command("reg delete HKLM\\Software\\Example /f")
    assert result["blocked"] is True
    assert result["level"] == "critical"


def test_normal_file_delete_is_destructive_not_silently_safe():
    result = classify_command('Remove-Item "$env:TEMP\\veio-test.txt"')
    assert result["level"] == "destructive"
    assert result["blocked"] is False


def test_embedded_python_file_deletion_is_detected():
    result = classify_command("python -c \"import shutil; shutil.rmtree('C:/Users/Public/tmp')\"")
    assert result["level"] == "destructive"
    assert result["findings"][0]["rule"] == "embedded-destructive-code"


def test_embedded_python_file_write_is_caution():
    result = classify_command("python -c \"open('notes.txt', 'w').write('x')\"")
    assert result["level"] == "caution"


def test_echo_of_dangerous_words_is_not_misclassified():
    result = classify_command('echo "format C: and rm -rf /"')
    assert result["level"] == "safe"
    assert result["blocked"] is False


def test_git_hard_reset_is_destructive():
    result = classify_command("git reset --hard HEAD~1")
    assert result["level"] == "destructive"


def test_shell_chains_report_the_highest_risk_segment():
    result = classify_command("Get-Process; Remove-Item .\\temp.txt")
    assert result["level"] == "destructive"


def test_oversized_command_fails_closed():
    result = classify_command("x" * 8_001)
    assert result["blocked"] is True
    assert result["findings"][0]["rule"] == "command-too-long"


def test_critical_command_inside_powershell_script_is_blocked():
    result = classify_command("powershell -Command \\"Clear-Disk -Number 0\\"")
    assert result["level"] == "critical"
    assert result["blocked"] is True


def test_critical_command_inside_python_script_is_blocked():
    result = classify_command("python -c \\"import os; os.system('format C:')\\"")
    assert result["level"] == "critical"
    assert result["blocked"] is True


def test_nested_critical_command_cannot_be_downgraded_by_file_deletion():
    result = classify_command("python -c \\"import os, shutil; os.system('format C:'); shutil.rmtree('C:/tmp')\\"")
    assert result["level"] == "critical"
    assert result["blocked"] is True
