# -*- coding: utf-8 -*-
"""اختبارات نقية لمسار الرسائل الصوتية في خادم ربط الموبايل (النظام #21).

تغطي: بوابة النطاق voice:send المقفولة افتراضيًا، وتحقق الحمولة
(النوع/الحجم بعد base64/المدة)، وتوصيل voice_note بمعالج مسجل.
بلا شبكة وبلا خادم حقيقي — دوال ثابتة ومدير على مجلد مؤقت فقط.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

import loky_link  # noqa: E402

VALID_VOICE = {"mime": "audio/ogg", "data": "AQID", "duration_ms": 1500}


def test_voice_scope_is_not_default():
    assert "voice:send" not in loky_link.DEFAULT_DEVICE_SCOPES


def test_voice_scope_is_valid_for_explicit_grant():
    assert "voice:send" in loky_link.VALID_DEVICE_SCOPES


def test_voice_scope_required():
    device = {"id": "d1", "scopes": ["chat"]}
    with pytest.raises(PermissionError):
        loky_link.LinkManager._require_device_scope(device, "voice:send")


def test_voice_scope_granted_passes():
    device = {"id": "d1", "scopes": ["chat", "voice:send"]}
    loky_link.LinkManager._require_device_scope(device, "voice:send")


def test_clean_voice_accepts_valid_payload():
    cleaned = loky_link.LinkManager._clean_voice(dict(VALID_VOICE))
    assert cleaned == {"mime": "audio/ogg", "data": "AQID", "duration_ms": 1500}


def test_clean_voice_defaults_mime_and_strips_whitespace():
    cleaned = loky_link.LinkManager._clean_voice({"data": "AQ ID\n"})
    assert cleaned["mime"] == "audio/ogg"
    assert cleaned["data"] == "AQID"
    assert cleaned["duration_ms"] == 0


def test_clean_voice_rejects_unsupported_mime():
    with pytest.raises(ValueError):
        loky_link.LinkManager._clean_voice({"mime": "audio/flac", "data": "AQID"})


def test_clean_voice_rejects_oversized_payload():
    big = "A" * (loky_link.MAX_VOICE_B64 + 1)
    with pytest.raises(ValueError):
        loky_link.LinkManager._clean_voice({"mime": "audio/ogg", "data": big})


def test_clean_voice_rejects_non_dict_and_bad_base64():
    with pytest.raises(ValueError):
        loky_link.LinkManager._clean_voice(["AQID"])
    with pytest.raises(ValueError):
        loky_link.LinkManager._clean_voice({"mime": "audio/ogg", "data": "!!"})


def test_clean_voice_clamps_invalid_duration():
    cleaned = loky_link.LinkManager._clean_voice(
        {"mime": "audio/ogg", "data": "AQID", "duration_ms": -5}
    )
    assert cleaned["duration_ms"] == 0
    cleaned = loky_link.LinkManager._clean_voice(
        {"mime": "audio/ogg", "data": "AQID", "duration_ms": loky_link.MAX_VOICE_MS + 1}
    )
    assert cleaned["duration_ms"] == 0


def test_voice_note_calls_registered_handler(tmp_path):
    seen = {}

    def handler(payload, device_id):
        seen["payload"] = payload
        seen["device_id"] = device_id
        return {"stored": "voice-1.ogg"}

    mgr = loky_link.LinkManager(tmp_path / "base", {"voice_note": handler})
    try:
        device = {"id": "d1", "scopes": ["chat", "voice:send"]}
        result = mgr.voice_note({"voice": dict(VALID_VOICE)}, device=device)
    finally:
        mgr.stop()
    assert result["ok"] is True
    assert result["stored"] == "voice-1.ogg"
    assert result["bytes"] == 4
    assert seen["device_id"] == "d1"
    assert seen["payload"]["mime"] == "audio/ogg"


def test_voice_note_fails_closed_without_handler(tmp_path):
    mgr = loky_link.LinkManager(tmp_path / "base", {})
    try:
        device = {"id": "d1", "scopes": ["chat", "voice:send"]}
        with pytest.raises(RuntimeError):
            mgr.voice_note({"voice": dict(VALID_VOICE)}, device=device)
    finally:
        mgr.stop()


def test_voice_note_requires_scope_even_with_handler(tmp_path):
    mgr = loky_link.LinkManager(tmp_path / "base", {"voice_note": lambda payload, device_id: {}})
    try:
        device = {"id": "d1", "scopes": ["chat"]}
        with pytest.raises(PermissionError):
            mgr.voice_note({"voice": dict(VALID_VOICE)}, device=device)
    finally:
        mgr.stop()
