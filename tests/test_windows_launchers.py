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



def test_installer_prefers_tested_python_versions_and_checks_existing_venv():
    script = (ROOT / "install_all.bat").read_text(encoding="utf-8")

    py312 = script.index("py -3.12 --version")
    py313 = script.index("py -3.13 --version")
    py311 = script.index("py -3.11 --version")
    assert py312 < py313 < py311

    assert (
        '".venv\\Scripts\\python.exe" -c "import sys; raise SystemExit(0 if '
        "(3, 11) <= sys.version_info[:2] < (3, 14) else 1)"
    ) in script
    assert "بيئة .venv الموجودة ليست Python 3.11 أو 3.12 أو 3.13" in script
    assert "ثبّت إحدى هذه النسخ" in script


def test_readme_optional_and_docling_commands_target_veio_venv():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    venv_python = ".venv" + chr(92) + "Scripts" + chr(92) + "python.exe"
    assert f"{venv_python} tools" + chr(92) + "install_requirements.py --list-optional" in readme
    assert f"{venv_python} tools" + chr(92) + "install_requirements.py --optional-package NAME" in readme
    assert f"{venv_python} -m pip install -r requirements-docling.txt" in readme
    assert "python tools/install_requirements.py --list-optional" not in readme
    assert "python -m pip install -r requirements-docling.txt" not in readme


def test_readme_explains_optional_avatar_and_fsrs_engines():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    assert "PySide6-WebEngine" in readme and "عارض الأفاتار ثلاثي الأبعاد" in readme
    assert "FSRS" in readme and "الجدولة التكيفية للمذاكرة" in readme


def test_windows_acceptance_runbooks_use_the_project_virtual_environment():
    runbook = (
        ROOT / "docs" / "plans" / "AVATAR_WINDOWS_CALIBRATION_RUNBOOK_AR.md"
    ).read_text(encoding="utf-8")
    avatar_acceptance = (
        ROOT / "docs" / "plans" / "AVATAR_DEVICE_ACCEPTANCE_AR.md"
    ).read_text(encoding="utf-8")
    browser_acceptance = (
        ROOT / "docs" / "plans" / "BROWSER_SESSION_LIFECYCLE_WINDOWS_ACCEPTANCE_AR.md"
    ).read_text(encoding="utf-8")

    venv_python = ".venv" + chr(92) + "Scripts" + chr(92) + "python.exe"
    assert f"{venv_python} tools" + chr(92) + "install_requirements.py --optional-package pyside6-webengine" in runbook
    assert "run_veio.bat" in runbook
    assert "pip install -r requirements.txt -r requirements-optional.txt" not in avatar_acceptance
    assert f"{venv_python} tools" + chr(92) + "install_requirements.py --optional-package pyside6-webengine" in avatar_acceptance
    assert "run_veio.bat" in avatar_acceptance
    assert f"{venv_python} tools" + chr(92) + "install_requirements.py --optional-package playwright" in browser_acceptance
    assert f"{venv_python} -m playwright install chromium" in browser_acceptance
    assert "python -m playwright install chromium" not in browser_acceptance
    assert "python main.py" not in browser_acceptance
    assert "run_veio.bat" in browser_acceptance
