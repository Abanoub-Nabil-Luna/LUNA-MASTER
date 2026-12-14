"""Regression tests for the Windows installation and launch scripts."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_installer_uses_only_the_project_virtual_environment_python():
    script = (ROOT / "install_all.bat").read_text(encoding="utf-8")

    assert 'set "VEIO_PYTHON=%CD%\\.venv\\Scripts\\python.exe"' in script
    assert '"%VEIO_PYTHON%" -m pip install --upgrade pip' in script
    assert '"%VEIO_PYTHON%" tools\\install_requirements.py' in script
    assert 'call ".venv\\Scripts\\activate.bat"' not in script
    assert "\npython -m pip " not in script
    assert "\npython tools\\" not in script


def test_launcher_uses_venv_python_and_propagates_main_exit_code():
    script = (ROOT / "run_veio.bat").read_text(encoding="utf-8")

    assert 'set "VEIO_PYTHON=%CD%\\.venv\\Scripts\\python.exe"' in script
    assert 'if not exist "%VEIO_PYTHON%"' in script
    assert '"%VEIO_PYTHON%" main.py' in script
    assert 'set "veio_exit=%errorlevel%"' in script
    assert "exit /b %veio_exit%" in script

    save_exit = script.index('set "veio_exit=%errorlevel%"')
    pause_after_failure = script.index("  pause", save_exit)
    return_exit = script.index("exit /b %veio_exit%", pause_after_failure)
    assert save_exit < pause_after_failure < return_exit


def test_diagnostic_launcher_also_uses_venv_python_and_preserves_exit_code():
    script = (ROOT / "diagnose_veio.bat").read_text(encoding="utf-8")

    assert '".venv\\Scripts\\python.exe" tools\\diagnostics\\diagnose_veio.py' in script
    assert "set \"diagnose_exit=%errorlevel%\"" in script
    assert "exit /b %diagnose_exit%" in script
