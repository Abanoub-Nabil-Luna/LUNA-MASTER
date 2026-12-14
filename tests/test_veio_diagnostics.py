"""Tests for the Windows-facing VEIO diagnostics."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "diagnostics"))

import diagnose_veio as diagnostics  # noqa: E402
import install_requirements as installer  # noqa: E402


def _prepare_minimal_diagnostic(monkeypatch, tmp_path, modules):
    monkeypatch.setattr(diagnostics, "ROOT", tmp_path)
    monkeypatch.setattr(diagnostics, "FILES", [])
    monkeypatch.setattr(diagnostics, "MODULES", modules)
    monkeypatch.setattr(diagnostics, "TOOLS", {})
    monkeypatch.setattr(diagnostics.importlib.util, "find_spec", lambda _name: None)
    monkeypatch.setattr(diagnostics.os, "getenv", lambda _key, default="": default)


def test_diagnostic_core_packages_stay_aligned_with_installer():
    assert diagnostics.CORE_DISTRIBUTIONS == installer.CORE


def test_missing_optional_package_is_nonfatal_and_has_exact_install_command(
    monkeypatch, tmp_path, capsys
):
    _prepare_minimal_diagnostic(
        monkeypatch, tmp_path, {"faster-whisper": "faster_whisper"}
    )

    assert diagnostics.main() == 0
    output = capsys.readouterr().out
    assert "MISSING (اختيارية) faster-whisper" in output
    assert (
        "python tools\\install_requirements.py --optional-package faster-whisper"
        in output
    )
    assert "مكتبات أساسية ناقصة: 0" in output


def test_missing_core_package_fails_and_points_to_core_installer(
    monkeypatch, tmp_path, capsys
):
    _prepare_minimal_diagnostic(monkeypatch, tmp_path, {"PySide6": "PySide6"})

    assert diagnostics.main() == 1
    output = capsys.readouterr().out
    assert "MISSING (أساسية) PySide6" in output
    assert "python tools\\install_requirements.py" in output


def test_diagnostic_batch_uses_venv_python_and_propagates_exit_code():
    script = (ROOT / "diagnose_veio.bat").read_text(encoding="utf-8")
    assert '".venv\\Scripts\\python.exe"' in script
    assert "if not exist \".venv\\Scripts\\python.exe\"" in script
    assert "exit /b %diagnose_exit%" in script
