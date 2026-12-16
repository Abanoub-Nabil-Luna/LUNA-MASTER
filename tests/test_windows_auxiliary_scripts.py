"""Regression tests for auxiliary Windows setup and diagnostics scripts."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_provider_diagnostics_requires_and_uses_veio_venv():
    script = (ROOT / "CHECK_VEIO.bat").read_text(encoding="utf-8")

    assert 'set "VEIO_PYTHON=%CD%\\.venv\\Scripts\\python.exe"' in script
    assert 'if not exist "%VEIO_PYTHON%"' in script
    assert '"%VEIO_PYTHON%" tools\\diagnostics\\diagnose_veio_setup.py' in script
    assert "exit /b %check_exit%" in script
    assert "\npython " not in script


def test_optional_installer_is_safe_by_default_and_supports_explicit_selection():
    script = (ROOT / "install_optional.bat").read_text(encoding="utf-8")

    assert 'set "VEIO_PYTHON=%CD%\\.venv\\Scripts\\python.exe"' in script
    assert 'if "%~1"=="" (' in script
    assert '"%VEIO_PYTHON%" tools\\install_requirements.py --list-optional' in script
    assert '"%VEIO_PYTHON%" tools\\install_requirements.py %*' in script
    assert "--optional-package pyside6-webengine" in script
    assert "--with-optional" in script
    assert "requirements-optional.txt" not in script


def test_local_build_uses_only_project_python_for_pyinstaller_and_pip():
    script = (ROOT / "build_veio.bat").read_text(encoding="utf-8")

    assert 'set "VEIO_PYTHON=%CD%\\.venv\\Scripts\\python.exe"' in script
    assert '"%VEIO_PYTHON%" -m PyInstaller --version' in script
    assert '"%VEIO_PYTHON%" -m pip install --upgrade pyinstaller' in script
    assert '"%VEIO_PYTHON%" -m PyInstaller --clean --noconfirm VEIO.spec' in script
    assert 'call ".venv\\Scripts\\activate.bat"' not in script
    assert "\npython -m " not in script


def test_avatar_windows_diagnostics_prefers_project_venv_before_path_fallback():
    script = (
        ROOT / "tools" / "veio-avatar-windows-diagnostics.ps1"
    ).read_text(encoding="utf-8")

    venv_lookup = 'Join-Path $ProjectRoot ".venv\\Scripts\\python.exe"'
    path_fallback = 'Get-Command "python.exe"'
    assert venv_lookup in script
    assert script.index(venv_lookup) < script.index(path_fallback)
    assert '$pythonSourceKind = "VEIO project .venv"' in script
    assert '"${pythonSourceKind}: $($pythonCommand.Source)"' in script
    assert '"$pythonSourceKind: $($pythonCommand.Source)"' not in script
    assert "python_source_kind = $pythonSourceKind" in script
    assert "$pythonCommand.Source -c $probeCode" in script


def test_packaged_device_check_uses_veio_branding():
    script = (
        ROOT / "packaging" / "windows" / "check_device_requirements.ps1"
    ).read_text(encoding="utf-8")

    assert "فحص متطلبات الجهاز لتشغيل VEIO على Windows" in script
    assert "فحص متطلبات الجهاز — VEIO" in script
    assert "VEIO-device-check.txt" in script
    assert "LUNA MASTER" not in script
    assert "LUNA-device-check.txt" not in script

def test_windows_ui_smoke_fails_when_required_screenshot_cannot_be_captured():
    script = (ROOT / "scripts" / "windows_ui_smoke.py").read_text(encoding="utf-8")

    start = script.index("def save_window(")
    end = script.index("\n\ndef find_button(", start)
    helper = script[start:end]

    assert "def save_window(window: QWidget, screen, output: Path, name: str) -> str:" in helper
    assert "Qt could not capture a non-empty screenshot" in helper
    assert "Qt could not save required screenshot artifact" in helper
    assert "return None" not in helper

def test_windows_ui_smoke_require_blur_rejects_disabled_or_simulated_modes():
    script = (ROOT / "scripts" / "windows_ui_smoke.py").read_text(encoding="utf-8")

    assert 'if args.require_blur and not report["glass"].get("native_blur_applied", False):' in script
    assert 'report["glass"].get("status", "unknown")' in script
    assert 'if not result["clear_succeeded"]:' in script
    assert 'if not result["checks"]["reapply_native_blur"]:' in script

def test_windows_ui_smoke_records_full_preview_capture_failure_before_writing_report():
    script = (ROOT / "scripts" / "windows_ui_smoke.py").read_text(encoding="utf-8")

    start = script.index('    try:\n        full_path = save_window(')
    end = script.index('    report["errors"] = errors', start)
    block = script[start:end]

    assert "except Exception as error:" in block
    assert 'errors.append(f"Full UI screenshot:' in block
    assert 'report["screenshots"].append(full_path)' in block




def test_windows_ui_smoke_exercises_production_violet_glass_controls():
    script = (ROOT / "scripts" / "windows_ui_smoke.py").read_text(encoding="utf-8")

    assert "from modules.ui.glass_chat import AttachmentChips, LunaStatusPill, PlusMenu, RailController" in script
    assert "def run_glass_components_smoke(" in script
    for check in (
        "luna_status_arabic_searching",
        "luna_status_english_executing",
        "plus_menu_opens",
        "plus_menu_per_message_flags",
        "plus_menu_resets_after_send",
        "attachment_chip_removal",
        "rail_hover_opens_overlay",
        "rail_blur_refreshes_floating_backdrop",
        "rail_hover_disable_closes_overlay",
    ):
        assert check in script
    assert '"violet_glass", "periwinkle"' in script
    assert '"glass_components"' in script
