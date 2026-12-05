"""Contract tests for the optional loopback voice gateway and sidecars."""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_voice_sidecar_sources_are_valid_python():
    for relative in (
        "modules/voice/luna_voice_gateway.py",
        "modules/voice/livekit_agent.py",
        "modules/voice/pipecat_agent.py",
    ):
        ast.parse((ROOT / relative).read_text(encoding="utf-8"), filename=relative)


def test_gateway_normalizes_bounded_chat_messages():
    pytest.importorskip("fastapi")
    from modules.voice.luna_voice_gateway import normalize_messages

    rows = normalize_messages([
        {"role": "system", "content": "تعليمات LUNA"},
        {"role": "user", "content": "ازيك"},
    ])
    assert rows == [
        {"role": "system", "content": "تعليمات LUNA"},
        {"role": "user", "content": "ازيك"},
    ]
    with pytest.raises(ValueError):
        normalize_messages([{"role": "tool", "content": "not allowed"}])
    with pytest.raises(ValueError):
        normalize_messages([{"role": "user", "content": "   "}])


def test_pipecat_adapter_uses_current_public_service_imports():
    source = (ROOT / "modules/voice/pipecat_agent.py").read_text(encoding="utf-8")
    assert "pipecat.services.openai.llm" in source
    assert "pipecat.services.whisper.stt" in source
    assert "pipecat.services.piper.tts" in source
    assert "pipecat.transports.smallwebrtc.transport" in source
    assert "pipecat.processors.aggregators.llm_response_universal" in source
    assert "OpenAILLMContext" not in source
    assert "transports.network.small_webrtc" not in source
    assert "await runner.add_workers(worker)" in source


def test_voice_gateway_router_restores_saved_provider_without_persisting_secrets(tmp_path, monkeypatch):
    pytest.importorskip("fastapi")
    import json
    import modules.voice.luna_voice_gateway as gateway

    class FakeRouter:
        def __init__(self):
            self.configured = None
        def configure(self, provider, model=None):
            self.configured = (provider, model)
        def is_ready(self):
            return True

    fake = FakeRouter()
    monkeypatch.setattr(gateway, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(gateway, "_get_router", gateway._get_router)
    monkeypatch.setattr("lok_model_router.ModelRouter.from_env", lambda: fake)
    (tmp_path / "provider_selection.json").write_text(
        json.dumps({"provider": "openai", "model": "gpt-test", "api_key": "must-not-be-used"}),
        encoding="utf-8",
    )
    if hasattr(gateway._get_router, "_router"):
        delattr(gateway._get_router, "_router")
    router = gateway._get_router()
    assert router is fake
    assert fake.configured == ("openai", "gpt-test")
    delattr(gateway._get_router, "_router")


def test_pipecat_service_manager_requires_python_311_or_newer():
    source = (ROOT / "modules/voice/service_manager.py").read_text(encoding="utf-8")
    assert "sys.version_info < (3, 11)" in source
    assert "Pipecat 1.18" in source
