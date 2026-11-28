"""Tests for the free image fallback (Pollinations, ON by default since V5; LOKY_FREE_IMAGE_FALLBACK=0 turns it off): when it is used, when it is NOT, rate limiting."""
import io
import urllib.error
import urllib.request

from PIL import Image

import loky_media_study_tools as m
from loky_media_study_tools import MediaStudyError, MediaStudyTools


def _png():
    buf = io.BytesIO()
    Image.effect_noise((96, 96), 80).convert("RGB").save(buf, format="PNG")
    return buf.getvalue()


class _Resp:
    def __init__(self, body, ctype="image/jpeg"):
        self.headers, self._b = {"Content-Type": ctype}, body
    def read(self, n=-1): return self._b
    def __enter__(self): return self
    def __exit__(self, *a): return False


def _setup(tmp_path, monkeypatch, flag=True, gemini=True):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("LOKY_IMAGE_PROVIDER", raising=False)
    if gemini:
        monkeypatch.setenv("GEMINI_API_KEY", "k")
    else:
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    if flag:
        monkeypatch.setenv("LOKY_FREE_IMAGE_FALLBACK", "1")
    else:
        monkeypatch.setenv("LOKY_FREE_IMAGE_FALLBACK", "0")
    monkeypatch.setattr(m.time, "sleep", lambda s: None)
    monkeypatch.setattr(MediaStudyTools, "_poll_last", 0.0)
    tools = MediaStudyTools(tmp_path, llm=None)

    def quota(url, body, headers):
        raise MediaStudyError("HTTP 429: quota")
    tools._post_json = quota
    return tools


def test_falls_back_to_free_service_after_paid_quota_error(tmp_path, monkeypatch):
    tools = _setup(tmp_path, monkeypatch)
    seen = []
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=0: seen.append(req.full_url) or _Resp(_png()))
    out = tools.generate_image("a red cube on a table", enhance=False, aspect="16:9")
    assert out.is_file() and "image.pollinations.ai" in seen[0] and "width=1344" in seen[0] and "nologo=true" in seen[0]
    with Image.open(out) as img:
        assert img.format == "PNG"
    row = tools._ledger_rows()[-1]
    assert row["vendor"] == "pollinations" and row["model"] == "flux"


def test_not_used_when_disabled(tmp_path, monkeypatch):
    tools = _setup(tmp_path, monkeypatch, flag=False)
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not be called")))
    try:
        tools.generate_image("a red cube on a table", enhance=False); assert False
    except MediaStudyError as exc:
        assert "429" in str(exc) and "pollinations" not in str(exc).lower()


def test_works_without_any_paid_key_when_enabled(tmp_path, monkeypatch):
    tools = _setup(tmp_path, monkeypatch, gemini=False)
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=0: _Resp(_png()))
    assert tools.generate_image("a lighthouse at dawn", enhance=False).is_file()


def test_html_error_page_is_rejected(tmp_path, monkeypatch):
    tools = _setup(tmp_path, monkeypatch)
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=0: _Resp(b"<html>" + b"x" * 3000, "text/html"))
    try:
        tools.generate_image("a lighthouse at dawn", enhance=False); assert False
    except MediaStudyError as exc:
        assert "لم ترجع صورة صالحة" in str(exc)


def test_retries_once_on_429_then_succeeds(tmp_path, monkeypatch):
    tools = _setup(tmp_path, monkeypatch)
    calls = []

    def urlopen(req, timeout=0):
        calls.append(1)
        if len(calls) == 1:
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many", {}, None)
        return _Resp(_png())
    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    assert tools.generate_image("a lighthouse at dawn", enhance=False).is_file() and len(calls) == 2


def test_persistent_429_gives_clear_message(tmp_path, monkeypatch):
    tools = _setup(tmp_path, monkeypatch)
    monkeypatch.setattr(urllib.request, "urlopen",
                        lambda req, timeout=0: (_ for _ in ()).throw(urllib.error.HTTPError(req.full_url, 429, "x", {}, None)))
    try:
        tools.generate_image("a lighthouse at dawn", enhance=False); assert False
    except MediaStudyError as exc:
        assert "15 ثانية" in str(exc)


def test_requests_are_spaced_to_respect_free_rate_limit(tmp_path, monkeypatch):
    tools = _setup(tmp_path, monkeypatch)
    sleeps = []
    monkeypatch.setattr(m.time, "sleep", lambda s: sleeps.append(round(s, 1)))
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=0: _Resp(_png()))
    tools.generate_image("first picture please", enhance=False)
    tools.generate_image("second picture please", enhance=False)
    assert any(s >= 10 for s in sleeps), sleeps  # the second request had to wait


def test_status_text_shows_fallback_state(tmp_path, monkeypatch):
    tools = _setup(tmp_path, monkeypatch, flag=True)
    assert "مفعّل" in tools.image_status_text()
    monkeypatch.setenv("LOKY_FREE_IMAGE_FALLBACK", "0")
    assert "متوقف" in tools.image_status_text()
    monkeypatch.delenv("LOKY_FREE_IMAGE_FALLBACK")
    assert "متوقف" not in tools.image_status_text()  # الافتراضي: شغال
