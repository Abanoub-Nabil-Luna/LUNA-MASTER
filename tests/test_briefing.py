# -*- coding: utf-8 -*-
"""بريفينج بدون موديل: تجميع أمين من مصادر محقونة، والغائب يظهر كغير متاح."""
from modules.core.loky_briefing import build_briefing


def test_briefing_with_sources():
    out = build_briefing(weather='23° صافي', tasks=['مراجعة كيمياء'], events=['4pm موعد'])
    assert '23° صافي' in out['text']
    assert 'مراجعة كيمياء' in out['text']
    assert '4pm موعد' in out['text']
    assert out['model_calls'] == 0


def test_briefing_missing_sources_shown_as_unavailable():
    out = build_briefing()
    assert 'غير متاح' in out['text']
    assert 'بدون أي توليد من نموذج' in out['text']


def test_briefing_empty_tasks_clean_message():
    out = build_briefing(weather='صافي', tasks=[])
    assert 'مفيش مهام مسجلة' in out['text']


from modules.core.loky_briefing import format_reminder_tasks


def test_format_reminder_tasks_basic():
    items = [{'content': 'مراجعة كيمياء', 'due': '2026-12-08T09:00'}, {'content': 'رياضة', 'due': ''}]
    out = format_reminder_tasks(items)
    assert out == ['[2026-12-08T09:00] مراجعة كيمياء', 'رياضة']


def test_format_reminder_tasks_unexpected_returns_none():
    assert format_reminder_tasks(None) is None
    assert format_reminder_tasks('oops') is None
    assert format_reminder_tasks([1, 2, 'x']) == []


def test_format_reminder_tasks_skips_empty_and_limits():
    items = [{'content': '', 'due': 'x'}, {'content': 'مهمة واحدة'}]
    assert format_reminder_tasks(items, limit=5) == ['مهمة واحدة']
