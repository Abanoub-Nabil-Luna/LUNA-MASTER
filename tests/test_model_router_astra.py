from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core" / "providers"))

from lok_model_router import ModelRouter  # noqa: E402


def test_openai_adapter_defaults_to_gpt_6_3_astra():
    router = ModelRouter("openai")
    assert router.model == "gpt-6.3-astra"
    assert router.endpoint == "https://api.openai.com/v1"


def test_openai_adapter_sends_astra_to_chat_completions(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "astra-test-secret")
    router = ModelRouter("openai")
    captured = {}

    def fake_post(url, payload, headers):
        captured.update(url=url, payload=payload, headers=headers)
        return {"choices": [{"message": {"content": "Astra ready"}}]}

    monkeypatch.setattr(router, "_post_json", fake_post)
    result = router.complete(
        [{"role": "user", "content": "hello"}],
        max_tokens=64,
    )

    assert result == "Astra ready"
    assert captured["url"] == "https://api.openai.com/v1/chat/completions"
    assert captured["payload"]["model"] == "gpt-6.3-astra"
    assert captured["payload"]["max_completion_tokens"] == 64
    assert captured["payload"]["reasoning_effort"] == "medium"
    assert "temperature" not in captured["payload"]
    assert "top_p" not in captured["payload"]
    assert captured["headers"]["Authorization"] == "Bearer astra-test-secret"


def test_astra_runtime_capabilities_do_not_overclaim_responses_features():
    catalog = {row["provider_id"]: row for row in ModelRouter.get_provider_catalog()}
    capabilities = catalog["openai"]["capabilities"]
    assert capabilities["streaming"] is True
    # VEIO's current OpenAI adapter does not yet bridge native tool_calls or images.
    assert capabilities["native_tool_calls"] is False
    assert capabilities["image_input"] is False
