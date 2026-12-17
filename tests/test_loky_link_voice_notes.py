# -*- coding: utf-8 -*-
"""اختبارات بيانات الرسائل الصوتية — pytest محلي خالص."""

import pytest

from modules.core.loky_link_voice_notes import (
    VoiceNoteError,
    display_title,
    estimate_size,
    playback_plan,
    validate_duration,
    validate_format,
)


def test_duration_bounds():
    assert validate_duration(1) == 1
    assert validate_duration(600) == 600
    assert validate_duration("90") == 90
    with pytest.raises(VoiceNoteError):
        validate_duration(0)
    with pytest.raises(VoiceNoteError):
        validate_duration(601)
    with pytest.raises(VoiceNoteError):
        validate_duration("x")


def test_format_validation():
    assert validate_format("OGG") == "ogg"
    with pytest.raises(VoiceNoteError):
        validate_format("flac")
    with pytest.raises(VoiceNoteError):
        validate_format("")


def test_estimate_size():
    assert estimate_size(10, "ogg") == 24_000 * 10 // 8
    assert estimate_size(10, "wav") == 256_000 * 10 // 8
    with pytest.raises(VoiceNoteError):
        estimate_size(0, "ogg")


def test_display_title():
    assert display_title(65, "ogg") == "رسالة صوتية، 1:05 (ogg)"
    assert display_title(9, "mp3") == "رسالة صوتية، 0:09 (mp3)"


def test_playback_plan():
    p = playback_plan(100, 2.0)
    assert p["effective_s"] == 50
    p2 = playback_plan(10, 0.5)
    assert p2["effective_s"] == 20
    with pytest.raises(VoiceNoteError):
        playback_plan(10, 3.0)
    with pytest.raises(VoiceNoteError):
        playback_plan(10, 0.4)
