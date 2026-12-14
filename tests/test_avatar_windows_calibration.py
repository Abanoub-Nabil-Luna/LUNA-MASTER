from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
from main_source import main_source as _main_source
MAIN = _main_source()
DIAGNOSTICS = (ROOT / "tools" / "veio-avatar-windows-diagnostics.ps1").read_text(encoding="utf-8")
RUNBOOK = (ROOT / "docs" / "plans" / "AVATAR_WINDOWS_CALIBRATION_RUNBOOK_AR.md").read_text(encoding="utf-8")


def test_settings_persist_voice_choice_rate_and_output_volume():
    assert "PARTIAL_FEATURES.state.get('voice_name', DEFAULT_VOICE) or DEFAULT_VOICE" in MAIN
    assert "PARTIAL_FEATURES.state['voice_name']" in MAIN
    assert "PARTIAL_FEATURES.state['voice_rate']" in MAIN
    assert "PARTIAL_FEATURES.state['voice_volume']" in MAIN
    assert "audio_output.setVolume(VOICE_VOLUME / 100.0)" in MAIN
    assert "settings_voice_speed_combo.currentIndexChanged.connect(settings_voice_speed_changed)" in MAIN
    assert "settings_voice_volume_slider.valueChanged.connect(settings_voice_volume_changed)" in MAIN


def test_voice_preview_uses_the_real_tts_path_and_respects_privacy_and_emergency():
    assert "def preview_luna_voice():" in MAIN
    assert "PARTIAL_FEATURES.state.get('privacy_mode') == 'private'" in MAIN
    assert "LOK.emergency_stopped or not CAPABILITIES.enabled('voice_output')" in MAIN
    assert "speak_text(" in MAIN and "force=True" in MAIN
    assert "settings_voice_preview_button.clicked.connect(preview_luna_voice)" in MAIN


def test_persona_settings_expose_all_four_persistent_sliders():
    assert "DEFAULT as PERSONA_DEFAULT, LABELS as PERSONA_LABELS, persona_values" in MAIN
    for key in ("humor", "bluntness", "detail", "formality"):
        assert f"'{key}'" in MAIN
        assert f"_persona_sliders[key]" in MAIN
    assert "QSlider(Qt.Horizontal)" in MAIN
    assert "persona_save_timer.timeout.connect(_save_persona_calibration)" in MAIN
    assert "refresh_system_prompt()" in MAIN
    assert "settings_persona_reset_button.clicked.connect(reset_luna_personality)" in MAIN


def test_windows_diagnostics_collects_device_and_runtime_readiness_without_recording():
    lowered = DIAGNOSTICS.lower()
    assert "get-ciminstance" in lowered
    assert "win32_videocontroller" in lowered
    assert "win32_sounddevice" in lowered
    assert "query_devices()" in lowered
    assert "modules/avatar3d/dist/index.html" in lowered
    assert "dist/veio/veio.exe" in lowered
    assert "sounddevice.rec(" not in lowered
    assert "sd.rec(" not in lowered
    assert "start-process" not in lowered
    assert "invoke-webrequest" not in lowered
    assert "pip install" not in lowered


def test_windows_calibration_runbook_covers_real_device_acceptance_and_limitations():
    assert "تجربة صوت LUNA" in RUNBOOK
    assert "شخصية LUNA" in RUNBOOK
    assert "Task Manager" in RUNBOOK
    assert "لم تُنفّذ جلسة قبول" in RUNBOOK
    assert "مزامنة العربية الحالية تقريبية" in RUNBOOK

def test_diagnostics_reports_source_build_toolchain_without_installing_or_downloading():
    lowered = DIAGNOSTICS.lower()
    assert 'get-command "node.exe"' in lowered
    assert 'get-command "npm.cmd"' in lowered
    assert '"node_js"' in lowered
    assert '"npm"' in lowered
    assert 'required_for = "source_build_only"' in lowered
    assert "node --version" not in lowered  # versions are queried through discovered executables
    assert "invoke-webrequest" not in lowered
    assert "npm install" not in lowered


def test_runbook_distinguishes_packaged_and_source_avatar_setup():
    assert "VEIO.exe" in RUNBOOK
    assert "Node.js إصدار 22" in RUNBOOK
    assert "npm run build" in RUNBOOK
    assert (
        ".venv" + chr(92) + "Scripts" + chr(92) + "python.exe tools"
        + chr(92) + "install_requirements.py --optional-package pyside6-webengine"
    ) in RUNBOOK
    assert "run_veio.bat" in RUNBOOK
    assert "4.27 MiB" in RUNBOOK
    assert "غياب ملف النموذج المنفصل لا يعني وحده" in RUNBOOK
