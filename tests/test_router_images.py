import re
from pathlib import Path

import pytest

from lok_model_router import ModelRouter, ModelRouterError

OK = {"candidates": [{"content": {"parts": [{"text": "الحل"}]}}]}


@pytest.fixture
def router(monkeypatch):
    for k in ("LOKY_PROVIDER_FALLBACKS", "LOKY_GEMINI_FALLBACK_MODELS", "LOKY_TASK_PROVIDER_MAP"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    return ModelRouter("gemini")


def test_gemini_gets_inline_image_and_study_keeps_thinking(router, monkeypatch):
    seen = []
    monkeypatch.setattr(router, "_post_json", lambda url, payload, h: (seen.append(payload), OK)[1])
    msgs = [{"role": "system", "content": "s"},
            {"role": "user", "content": "حل", "images": [{"mime": "image/png", "data": "QUJD"}]}]
    assert router.complete(msgs, purpose="study") == "الحل"
    parts = seen[0]["contents"][0]["parts"]
    assert parts[1] == {"inlineData": {"mimeType": "image/png", "data": "QUJD"}}
    assert "thinkingConfig" not in seen[0]["generationConfig"]       # المذاكرة بتفكير كامل


def test_images_need_gemini(monkeypatch):
    for k in ("GEMINI_API_KEY", "LOKY_PROVIDER_FALLBACKS", "LOKY_GEMINI_FALLBACK_MODELS", "LOKY_TASK_PROVIDER_MAP"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "g")
    r = ModelRouter("groq")
    with pytest.raises(ModelRouterError) as e:
        r.complete([{"role": "user", "content": "x", "images": [{"data": "QQ=="}]}], purpose="study")
    assert "Gemini" in str(e.value)


def test_main_mobile_chat_signature_and_study_wiring():
    src = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    assert "def _mobile_chat(text, history, mode='chat', images=None, profile='')" in src
    assert "purpose='study' if study else 'chat'" in src and "build_study_system" in src
