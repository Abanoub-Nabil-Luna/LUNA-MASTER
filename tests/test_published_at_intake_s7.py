# -*- coding: utf-8 -*-
"""اختبارات حقل تاريخ النشر في بوابة استقبال الأحداث — نظام #7 (طبقة التخزين).

تغطي الحلقة الموثقة: lok_web يستخرج published_at من مصادر الويب
(test_web_published_dates.py) وDeepResearchEngine يخزنه في فهرسه؛ هذا
الملف يثبت أن البوابة العامة EventIntake تحمل الحقل نفسه فصلًا صريحًا
عن occurred_at لكل حدث خارجي — بما فيها نتائج البحث القادمة كأحداث.

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "modules" / "core"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from modules.integration.veio_event_intake import (  # noqa: E402
    EventIntake,
    IntakeError,
    extract_published_at,
    normalize_external_event,
)


class _BusSpy:
    """ناقل وهمي يلتقط النشر — EventIntake يكتفي بواجهة publish."""

    def __init__(self):
        self.published = []

    def publish(self, topic, payload, source=""):
        self.published.append((topic, payload, source))


def test_extract_from_known_keys_only():
    assert extract_published_at({'published_at': '2025-04-01T10:00:00+00:00'}) == '2025-04-01T10:00:00+00:00'
    assert extract_published_at({'datePublished': '2025-04-01T10:00:00Z'}) == '2025-04-01T10:00:00+00:00'
    assert extract_published_at({'meta': {'article:published_time': '2025-04-01T10:00:00Z'}}) == '2025-04-01T10:00:00+00:00'
    # لا تخمين من نص حر ولا من مفاتيح غريبة
    assert extract_published_at({'publishedWhen': '2025-04-01'}) is None
    assert extract_published_at({'published_at': 'بلا تاريخ'}) is None
    assert extract_published_at({'published_at': '2025-04-01T10:00:00'}) is None  # بلا توقيت صريح
    assert extract_published_at('نص فقط') is None
    assert extract_published_at(None) is None


def test_normalize_keeps_published_separate_from_occurred():
    event = normalize_external_event(
        source='web', kind='research.result',
        payload={'title': 'تقرير', 'published_at': '2020-01-01T00:00:00Z'},
        external_id='a-1', occurred_at='2025-06-01T08:00:00+00:00')
    assert event['published_at'] == '2020-01-01T00:00:00+00:00'
    assert event['occurred_at'] == '2025-06-01T08:00:00+00:00'
    assert event['published_at'] != event['occurred_at']
    # التاريخ لا يدخل مفتاح التكرار
    assert '2020' not in event['event_key']


def test_explicit_param_wins_and_invalid_raises():
    event = normalize_external_event(
        source='web', kind='research.result',
        payload={'published_at': '1999-01-01T00:00:00Z'},
        external_id='a-2', published_at='2025-04-01T10:00:00+03:00')
    assert event['published_at'] == '2025-04-01T10:00:00+03:00'
    with pytest.raises(IntakeError):
        normalize_external_event(source='web', kind='r', payload={},
                                 external_id='a-3', published_at='ليس تاريخًا')


def test_intake_stores_published_at():
    spy = _BusSpy()
    intake = EventIntake(spy)
    event = intake.submit(
        source='web', kind='research.result',
        payload={'title': 'خبر', 'meta': {'article:published_time': '2020-01-01T00:00:00Z'}},
        external_id='news-1', occurred_at='2025-06-01T08:00:00+00:00')
    assert event is not None
    assert event['published_at'] == '2020-01-01T00:00:00+00:00'
    assert event['occurred_at'] == '2025-06-01T08:00:00+00:00'
    assert spy.published and spy.published[0][0] == 'integration.event_received'


def test_dedupe_ignores_published_date_changes():
    spy = _BusSpy()
    intake = EventIntake(spy)
    first = intake.submit(source='web', kind='research.result',
                          payload={'published_at': '2020-01-01T00:00:00Z'},
                          external_id='same-1')
    again = intake.submit(source='web', kind='research.result',
                          payload={'published_at': '2030-01-01T00:00:00Z'},
                          external_id='same-1')
    assert first is not None and again is None
    assert intake.rejected_duplicates == 1