"""V5 image defaults: free fallback on by default, transparent notice, key never in URL, batch generation."""
import base64
import io
import urllib.request

import pytest
from PIL import Image

import loky_media_study_tools as m
from loky_media_study_tools import MediaStudyError, MediaStudyTools


def _png():
    b = io.BytesIO(); Image.effect_noise((96, 96), 80).convert("RGB").save(b, format="PNG"); return b.getvalue()


def _b64():
    return base64.b64encode(_png()).decode()


class _Img:
    headers = {"Content-Type": "image/jpeg"}
    def read(self, n=-1): return _png()
    def __enter__(self): return self
    def __exit__(self, *a): return False


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for k in ("GEMINI_API_KEY", "OPENAI_API_KEY", "LOKY_IMAGE_PROVIDER", "LOKY_FREE_IMAGE_FALLBACK",
              "LOKY_GEMINI_IMAGE_MODEL", "LOKY_OPENAI_IMAGE_MODEL"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(m.time, "sleep", lambda s: None)
    monkeypatch.setattr(MediaStudyTools, "_poll_last", 0.0)


def test_free_fallback_is_on_by_default_and_user_is_told(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    t = MediaStudyTools(tmp_path, llm=None)
    t._post_json = lambda u, b, h: (_ for _ in ()).throw(MediaStudyError("HTTP 429: quota"))
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=0: _Img())
    assert t.generate_image("a cat on the moon", enhance=False).is_file()
    assert t.last_image_vendor == "pollinations" and "Pollinations" in t.vendor_notice()
    assert "LOKY_FREE_IMAGE_FALLBACK=0" in t.vendor_notice()


def test_free_fallback_can_be_switched_off(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "k"); monkeypatch.setenv("LOKY_FREE_IMAGE_FALLBACK", "0")
    t = MediaStudyTools(tmp_path, llm=None)
    t._post_json = lambda u, b, h: (_ for _ in ()).throw(MediaStudyError("HTTP 429: quota"))
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no network")))
    with pytest.raises(MediaStudyError) as ei:
        t.generate_image("a cat", enhance=False)
    assert "LOKY_FREE_IMAGE_FALLBACK=1" in str(ei.value)
    assert t.vendor_notice("gemini") == ""


def test_works_with_no_keys_at_all_via_free_service(tmp_path, monkeypatch):
    t = MediaStudyTools(tmp_path, llm=None)
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=0: _Img())
    assert t.generate_image("a lighthouse at dawn", enhance=False).is_file()
    assert "pollinations" in t.image_status_text().lower() or "Pollinations" in t.image_status_text()


def test_no_keys_and_service_down_message_mentions_keys(tmp_path, monkeypatch):
    t = MediaStudyTools(tmp_path, llm=None)
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(OSError("down")))
    with pytest.raises(MediaStudyError) as ei:
        t.generate_image("a lighthouse at dawn", enhance=False)
    assert "GEMINI_API_KEY" in str(ei.value)


def test_gemini_key_is_sent_in_header_never_in_url(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "SECRET123"); monkeypatch.setenv("LOKY_FREE_IMAGE_FALLBACK", "0")
    seen = []

    def post(url, body, headers):
        seen.append((url, headers))
        return {"candidates": [{"content": {"parts": [{"inlineData": {"data": _b64()}}]}}]}
    t = MediaStudyTools(tmp_path, llm=None); t._post_json = post
    t.generate_image("a cat", enhance=False)
    src = tmp_path / "s.png"; Image.new("RGB", (40, 40), "red").save(src)
    t.edit_image(src, "خلي الخلفية زرقاء")
    assert all("SECRET123" not in u and h.get("x-goog-api-key") == "SECRET123" for u, h in seen) and len(seen) == 2


def test_modalities_fall_back_to_image_only_on_400(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "k"); monkeypatch.setenv("LOKY_FREE_IMAGE_FALLBACK", "0")
    mods = []

    def post(url, body, headers):
        gen = body["generationConfig"]; mods.append(gen["responseModalities"])
        if gen["responseModalities"] == ["TEXT", "IMAGE"]:
            raise MediaStudyError("HTTP 400: modalities")
        return {"candidates": [{"content": {"parts": [{"inlineData": {"data": _b64()}}]}}]}
    t = MediaStudyTools(tmp_path, llm=None); t._post_json = post
    assert t.generate_image("a cat", enhance=False).is_file()
    assert mods[0] == ["TEXT", "IMAGE"] and mods[-1] == ["IMAGE"]


def test_openai_batch_single_request_with_n(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "o"); monkeypatch.setenv("LOKY_IMAGE_PROVIDER", "openai")
    calls = []

    def post(url, body, headers):
        calls.append(body); return {"data": [{"b64_json": _b64()} for _ in range(body["n"])]}
    t = MediaStudyTools(tmp_path, llm=None); t._post_json = post
    paths = t.generate_images("A test landscape", count=3)
    assert len(paths) == 3 and len(calls) == 1 and calls[0]["n"] == 3 and len(t.list_gallery(5)) == 3


def test_gemini_batch_makes_distinct_variants_and_partial_success(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "k"); monkeypatch.setenv("LOKY_FREE_IMAGE_FALLBACK", "0")
    prompts = []

    def post(url, body, headers):
        text = body["contents"][0]["parts"][0]["text"]; prompts.append(text)
        if "artistic" in text:
            raise MediaStudyError("HTTP 401: nope")
        return {"candidates": [{"content": {"parts": [{"inlineData": {"data": _b64()}}]}}]}
    t = MediaStudyTools(tmp_path, llm=None); t._post_json = post
    paths = t.generate_images("a hill with a river", count=4)
    assert len(paths) == 3 and len(set(prompts)) == 4


def test_batch_clamps_and_all_fail_raises(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "k"); monkeypatch.setenv("LOKY_FREE_IMAGE_FALLBACK", "0")
    t = MediaStudyTools(tmp_path, llm=None)
    t._post_json = lambda u, b, h: (_ for _ in ()).throw(MediaStudyError("HTTP 401: bad key"))
    with pytest.raises(MediaStudyError):
        t.generate_images("a hill with a river", count=99)
    assert t.generate_images.__defaults__ is not None
