import base64
import io
from pathlib import Path

import pytest
from PIL import Image

from loky_media_study_tools import MediaStudyTools, MediaStudyError


def _png_bytes():
    buffer = io.BytesIO()
    Image.effect_noise((128, 128), 100).convert("RGB").save(buffer, format="PNG")
    return buffer.getvalue()


def test_gemini_image_success_uses_stable_model_and_saves_verified_png(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("LOKY_IMAGE_PROVIDER", "gemini")
    monkeypatch.setenv("LOKY_FREE_IMAGE_FALLBACK", "0")
    image_b64 = base64.b64encode(_png_bytes()).decode()
    calls = []

    def fake_post(url, payload, headers):
        calls.append((url, payload))
        return {"candidates": [{"content": {"parts": [
            {"text": "Generated"},
            {"inlineData": {"mimeType": "image/png", "data": image_b64}}
        ]}}]}

    tools = MediaStudyTools(tmp_path)
    monkeypatch.setattr(tools, "_post_json", fake_post)
    path = tools.generate_image("A small blue test image", enhance=False)
    assert path.is_file()
    assert path.suffix == ".png"
    assert calls[0][0].find("/models/gemini-3.1-flash-image:generateContent") >= 0
    with Image.open(path) as img:
        assert img.size == (128, 128)


def test_gemini_quota_failure_uses_configured_free_fallback(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("LOKY_IMAGE_PROVIDER", "gemini")
    monkeypatch.setenv("LOKY_FREE_IMAGE_FALLBACK", "1")
    tools = MediaStudyTools(tmp_path)

    def fail_google(*args, **kwargs):
        raise MediaStudyError("HTTP 429: quota exceeded")

    monkeypatch.setattr(tools, "_post_json", fail_google)
    monkeypatch.setattr(tools, "_pollinations_image", lambda prompt, aspect: _png_bytes())
    path = tools.generate_image("A small blue test image", enhance=False)
    assert path.is_file()
    assert tools.image_gallery(1)[0]["vendor"] == "pollinations"


def test_old_gemini_text_model_setting_is_migrated(monkeypatch):
    from lok_model_router import ModelRouter
    monkeypatch.setenv("LOKY_GEMINI_MODEL", "gemini-2.5-flash")
    router = ModelRouter("gemini")
    assert router.model == "gemini-3.8-flash"
    assert __import__("os").environ["LOKY_GEMINI_MODEL"] == "gemini-3.8-flash"
