# -*- coding: utf-8 -*-
"""Integration audit: every externally adopted component is present, wired, and honest.

Guards the adoption record (docs/research/GITHUB_COMPONENTS_ADOPTED.md) against
drift: each adopted component must map to a real project module, the capability
runtime hub must expose every adopted in-process engine, groups 1-13 plus the
study/podcast/social/memory/browser wiring must stay importable, and vendored
reference snapshots under docs/research/imported/ must never be imported by
runtime code.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for path in (str(REPO), str(CORE)):
    if path not in sys.path:
        sys.path.insert(0, path)

from luna_capability_runtime import CapabilityRuntime  # noqa: E402


ADOPTED_COMPONENTS = {
    "StatsForecast": REPO / "modules" / "core" / "luna_forecasting.py",
    "DeepEval pattern": REPO / "modules" / "core" / "loky_quality_lab.py",
    "SelfCheckGPT pattern": REPO / "modules" / "core" / "loky_cognition.py",
    "Mem0 embedding pattern": REPO / "modules" / "core" / "loky_embeddings.py",
    "JARVIS Google Calendar": REPO / "modules" / "core" / "integrations" / "luna_google_calendar.py",
    "OpenClaw SSRF guard": REPO / "modules" / "core" / "integrations" / "luna_integrations.py",
    "OpenEidon outbound guard": REPO / "modules" / "foundation" / "outbound_guard.py",
    "openWakeWord adapter": REPO / "modules" / "core" / "core_voice" / "lok_wake_word.py",
    "RealtimeSTT adapter": REPO / "modules" / "core" / "core_voice" / "loky_speech.py",
    "QwenCleo-ASR adapter": REPO / "modules" / "core" / "features" / "loky_qwencleo.py",
    "VoiceTuT-TTS adapter": REPO / "modules" / "core" / "core_voice" / "loky_speech.py",
    "Playwright browser agent": REPO / "modules" / "core" / "loky_browser_agent.py",
    "pywinauto UIA": REPO / "modules" / "core" / "loky_windows_uia.py",
    "LobsterAI office safety": REPO / "modules" / "core" / "integrations" / "loky_office_package.py",
    "Hermes/Holix subagents": REPO / "modules" / "core" / "luna_subagents.py",
    "Docling reader": REPO / "modules" / "core" / "integrations" / "luna_docling.py",
}

ADDITIONAL_WIRED_MODULES = {
    "browser_agent": REPO / "modules" / "core" / "loky_browser_agent.py",
    "memory_plus": REPO / "modules" / "core" / "loky_memory_plus.py",
    "agent_loop": REPO / "modules" / "core" / "loky_agent_loop.py",
    "study_suite": REPO / "modules" / "study" / "loky_study_suite.py",
    "podcast_studio": REPO / "modules" / "study" / "lok_podcast_studio.py",
    "social_engine": REPO / "modules" / "core" / "ui_support" / "loky_social_engine.py",
    "accuracy": REPO / "modules" / "core" / "luna_accuracy.py",
    "partial_features": REPO / "modules" / "core" / "lok_partial_features.py",
    "windows_native": REPO / "modules" / "core" / "loky_windows_native.py",
    "providers": REPO / "modules" / "core" / "loky_providers.py",
}

VOICE_VISION_ROWS = {
    "background_voice_listener": REPO / "modules" / "voice" / "luna_background_voice.py",
    "speaker_recognition": REPO / "modules" / "voice" / "luna_speaker_recognition.py",
    "meeting_notes": REPO / "modules" / "voice" / "luna_meeting_notes.py",
    "overlapping_speech": REPO / "modules" / "voice" / "loky_overlapping_speech.py",
    "cinematic_tts": REPO / "modules" / "voice" / "luna_cinematic_tts.py",
    "screen_ocr": REPO / "modules" / "vision" / "luna_screen_ocr.py",
}


@pytest.fixture(scope="module")
def snapshot_rows():
    runtime = CapabilityRuntime(project_root=REPO)
    return {row["key"]: row for row in runtime.snapshot()}


def test_every_adopted_component_maps_to_a_real_project_module():
    for label, path in ADOPTED_COMPONENTS.items():
        assert path.is_file(), f"adopted component missing: {label} -> {path}"


def test_every_wired_group_module_exists():
    for label, path in ADDITIONAL_WIRED_MODULES.items():
        assert path.is_file(), f"wired module missing: {label} -> {path}"
    main_text = (REPO / "main.py").read_text(encoding="utf-8")
    for group in range(1, 14):
        needle = f"loky_group{group}"
        assert needle in main_text, f"main.py no longer imports {needle}"
    assert "loky_extra_hub" in main_text


def test_voice_and_vision_modules_are_exposed_in_the_hub(snapshot_rows):
    for key, path in VOICE_VISION_ROWS.items():
        assert path.is_file(), f"module missing for hub row {key}: {path}"
        row = snapshot_rows[key]
        assert row["state"] == "adapted", f"{key} reported {row['state']}"
        assert row["runtime"], f"{key} has no runtime path"
        assert path.name in row["runtime"] or path.as_posix() in row["runtime"]


def test_hub_snapshot_is_superset_of_previous_33_rows(snapshot_rows):
    previous = {
        "agno", "aider", "browser_use", "crewai", "hermes_agent", "holix",
        "langgraph", "leon", "letta", "livekit_agents", "lobsterai", "markitdown",
        "mem0", "openhands", "openvoiceos", "openwakeword", "openeidon", "pipecat",
        "pydantic_ai", "pywinauto", "qwen_computer_use", "qwencleo_asr",
        "realtimestt", "statsforecast", "voicetut_tts", "windows_mcp",
        "hardware_intelligence", "network_intelligence", "docling",
        "data_science", "windows_sandbox", "wasm_plugin_runtime",
        "outbound_credential_guard",
    }
    missing = previous - set(snapshot_rows)
    assert not missing, f"hub lost previously wired rows: {sorted(missing)}"


def test_forecast_time_series_tool_is_registered():
    from luna_capability_runtime import CapabilityRuntime

    runtime = CapabilityRuntime(project_root=REPO)
    names = {spec["name"] for spec in runtime.tool_specs()}
    assert "forecast_time_series" in names


def test_openwakeword_hub_row_reflects_backend_config(snapshot_rows):
    row = snapshot_rows["openwakeword"]
    assert row["state"] in {"adapted", "configured", "needs_setup", "partial", "unsupported"}
    assert "lok_wake_word" in row["runtime"] or "openwakeword" in row["detail"].casefold()


def test_vendored_reference_snapshots_are_never_imported_at_runtime():
    offenders = []
    for path in list((REPO / "modules").rglob("*.py")) + [REPO / "main.py"]:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = line.strip()
            if not (stripped.startswith("import ") or stripped.startswith("from ")):
                continue
            if "docs.research" in stripped or "research.imported" in stripped or "docs/research" in stripped:
                offenders.append(f"{path.relative_to(REPO)}: {stripped}")
    assert not offenders, f"runtime code imports vendored snapshots: {offenders}"


def test_vendored_snapshot_directories_are_present_and_read_only_reference():
    imported = REPO / "docs" / "research" / "imported"
    assert imported.is_dir()
    dirs = [item for item in imported.iterdir() if item.is_dir()]
    assert len(dirs) >= 20, f"expected the vendored snapshot library, found {len(dirs)}"
