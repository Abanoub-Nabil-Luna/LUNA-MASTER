# -*- coding: utf-8 -*-
"""اختبارات pytest النقية للملخص اليومي (شبكة معطلة)."""
import pytest
from datetime import date

from modules.core.loky_link_daily_digest import DailyActivity, DailyDigestBuilder

D = date(2025, 3, 9)


def test_bump_counts_directions():
    a = DailyActivity(day=D)
    a.bump("c1", "sent")
    a.bump("c1", "sent", attachments=2)
    a.bump("c2", "received", voice_seconds=95.0)
    assert a.sent == 2 and a.received == 1
    assert a.attachments == 2
    assert a.voice_seconds == pytest.approx(95.0)


def test_bump_rejects_bad_direction():
    a = DailyActivity(day=D)
    with pytest.raises(ValueError):
        a.bump("c1", "sideways")


def test_headline_tones():
    b = DailyDigestBuilder()
    quiet = DailyActivity(day=D)
    assert "يوم هادئ" in b.headline(quiet)
    normal = DailyActivity(day=D, sent=3, received=5)
    assert "يوم عادي: 8 رسالة" in b.headline(normal)
    busy = DailyActivity(day=D, sent=10, received=14)
    assert "يوم نشط: 24 رسالة" in b.headline(busy)
    assert "10 مرسلة" in b.headline(busy)


def test_busiest_conversation():
    b = DailyDigestBuilder()
    empty = DailyActivity(day=D)
    assert b.busiest_conversation(empty) == ("", 0)
    a = DailyActivity(day=D)
    for _ in range(5):
        a.bump("c9", "sent")
    a.bump("c2", "received")
    assert b.busiest_conversation(a) == ("c9", 5)


def test_bullets_cap_and_content():
    b = DailyDigestBuilder(max_lines=2)
    a = DailyActivity(day=D, attachments=3, voice_seconds=125.0)
    a.bump("cx", "sent")
    out = b.bullets(a)
    assert len(out) == 2
    assert out[0] == "مرفقات: 3"
    assert out[1] == "صوت: 2د 5ث"


def test_build_text_joins_lines():
    b = DailyDigestBuilder()
    a = DailyActivity(day=D, sent=1, received=1)
    a.bump("c1", "sent")
    text = b.build_text(a)
    lines = text.split("\n")
    assert lines[0].startswith("يوم عادي")
    assert len(lines) <= 1 + b._max


def test_negative_values_rejected():
    a = DailyActivity(day=D)
    with pytest.raises(ValueError):
        a.bump("c1", "sent", attachments=-1)
    with pytest.raises(ValueError):
        DailyDigestBuilder(max_lines=0)
