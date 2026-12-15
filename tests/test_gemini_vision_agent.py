# -*- coding: utf-8 -*-
"""سلوك عميل الرؤية GeminiVision (النظام 27 — رؤية وكيل الكمبيوتر).

يغطي اختيار النموذج وترحيل النماذج القديمة، شكل جسم الطلب، فلترة أجزاء
التفكير، وإعادة المحاولة على 429 وتحويل الأخطاء — بلا شبكة.
"""
from __future__ import annotations

import base64
import io
import json
import urllib.error
import urllib.request

import pytest

from loky_computer_agent import AgentError, GeminiVision


class _Response:
    def __init__(self, payload):
        self._payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self._payload


def _parts_response(*parts):
    return {"candidates": [{"content": {"parts": list(parts)}}]}


def _http_error(code):
    return urllib.error.HTTPError("http://x", code, "err", {}, io.BytesIO(b""))


# ---------------- اختيار النموذج ----------------

def test_default_model_and_legacy_migration(monkeypatch):
    monkeypatch.delenv("LOKY_AGENT_MODEL", raising=False)
    monkeypatch.delenv("LOKY_GEMINI_MODEL", raising=False)
    assert GeminiVision("k").model == "gemini-3.8-flash"
    # نموذج نصي قديم لم يعد معروضًا للمستخدمين الجدد يُرحَّل تلقائيًا.
    assert GeminiVision("k", model="gemini-2.5-flash").model == "gemini-3.8-flash"
    assert GeminiVision("k", model="gemini-3-pro").model == "gemini-3-pro"


def test_model_from_environment(monkeypatch):
    monkeypatch.setenv("LOKY_AGENT_MODEL", "custom-model")
    monkeypatch.delenv("LOKY_GEMINI_MODEL", raising=False)
    assert GeminiVision("k").model == "custom-model"


# ---------------- شكل الطلب والنجاح ----------------

def test_call_success_filters_thought_parts(monkeypatch):
    captured = {}

    def fake_urlopen(req, timeout=0):
        captured["url"] = req.full_url
        captured["body"] = json.loads(req.data.decode("utf-8"))
        return _Response(_parts_response(
            {"thought": True, "text": "سر"},
            {"text": "جزء1"},
            {"text": "جزء2"},
        ))

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    out = GeminiVision("secret", model="m1")("نظام", "اشرح", b"\x00jpeg", json_mode=False)
    assert out == "جزء1جزء2"
    assert captured["url"].endswith("/models/m1:generateContent")
    assert "secret" not in captured["url"]
    body = captured["body"]
    assert body["systemInstruction"]["parts"][0]["text"] == "نظام"
    user_parts = body["contents"][0]["parts"]
    assert user_parts[0]["text"] == "اشرح"
    assert user_parts[1]["inlineData"]["mimeType"] == "image/jpeg"
    assert base64.b64decode(user_parts[1]["inlineData"]["data"]) == b"\x00jpeg"
    cfg = body["generationConfig"]
    assert cfg["temperature"] == 0.4
    assert cfg["maxOutputTokens"] == 1500
    assert "responseMimeType" not in cfg


def test_json_mode_sends_json_mime_type(monkeypatch):
    captured = {}

    def fake_urlopen(req, timeout=0):
        captured["body"] = json.loads(req.data.decode("utf-8"))
        return _Response(_parts_response({"text": "{}"}))

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    GeminiVision("k")("نظام", "نص", b"img", json_mode=True)
    cfg = captured["body"]["generationConfig"]
    assert cfg["responseMimeType"] == "application/json"
    assert cfg["temperature"] == 0.2
    assert cfg["maxOutputTokens"] == 600


# ---------------- إعادة المحاولة والأخطاء ----------------

def test_call_retries_once_after_429(monkeypatch):
    import loky_computer_agent

    sleeps = []
    monkeypatch.setattr(loky_computer_agent.time, "sleep", lambda s: sleeps.append(s))
    attempts = []

    class _Flaky:
        def __call__(self, req, timeout=0):
            attempts.append(1)
            if len(attempts) == 1:
                raise _http_error(429)
            return _Response(_parts_response({"text": "تم"}))

    monkeypatch.setattr(urllib.request, "urlopen", _Flaky())
    assert GeminiVision("k")("نظام", "نص", b"img") == "تم"
    assert len(attempts) == 2
    assert sleeps == [6]


def test_call_429_exhausted_raises_quota_error(monkeypatch):
    import loky_computer_agent

    sleeps = []
    monkeypatch.setattr(loky_computer_agent.time, "sleep", lambda s: sleeps.append(s))

    def always_429(req, timeout=0):
        raise _http_error(429)

    monkeypatch.setattr(urllib.request, "urlopen", always_429)
    with pytest.raises(AgentError, match="429"):
        GeminiVision("k")("نظام", "نص", b"img")
    assert len(sleeps) == 2  # بعد المحاولتين الأوليتين فقط


def test_call_http_error_mapped_to_agent_error(monkeypatch):
    def server_error(req, timeout=0):
        raise _http_error(500)

    monkeypatch.setattr(urllib.request, "urlopen", server_error)
    with pytest.raises(AgentError, match="HTTP 500"):
        GeminiVision("k")("نظام", "نص", b"img")


def test_call_unexpected_shape_raises_agent_error(monkeypatch):
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=0: _Response({"unexpected": True}))
    with pytest.raises(AgentError, match="رد غير متوقع"):
        GeminiVision("k")("نظام", "نص", b"img")


def test_call_connection_failure_raises_agent_error(monkeypatch):
    def refused(req, timeout=0):
        raise urllib.error.URLError("refused")

    monkeypatch.setattr(urllib.request, "urlopen", refused)
    with pytest.raises(AgentError, match="تعذر الاتصال"):
        GeminiVision("k")("نظام", "نص", b"img")
