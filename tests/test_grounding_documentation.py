"""اختبارات توثيق التأسيس (grounding) في ردود المحادثة — نظام #2."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "modules" / "core"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from loky_cognition import ThinkResult, ThinkingEngine, format_result


def test_format_result_documents_checked_sources():
    res = ThinkResult(answer='جواب تجريبي', confidence=80, stages=['مسودة'],
                      sources_count=3, grounding_issues_count=1)
    out = format_result(res)
    assert 'توثيق التحقق' in out
    assert '3 مصدرًا' in out
    assert 'ملاحظات التأسيس المسجلة: 1' in out


def test_format_result_documents_absence_of_sources_honestly():
    res = ThinkResult(answer='جواب تجريبي', confidence=70, stages=['مسودة'])
    out = format_result(res)
    assert 'توثيق التحقق' in out
    assert 'لم تُفحص الإجابة ضد مصادر خارجية' in out


def test_think_reports_sources_count_and_documentation():
    def llm(messages, task):
        return 'الإجابة النهائية: الشبكة المحلية تعمل بشكل طبيعي اليوم.'
    engine = ThinkingEngine(llm, samples=1)
    res = engine.think('إيه رأيك في حالة الشبكة النهارده؟',
                       sources=['تقرير الشبكة المحلية: كل الخدمات تعمل بشكل طبيعي.'])
    assert res.sources_count == 1
    assert 'توثيق التحقق' in format_result(res)


def test_think_without_sources_documents_honest_gap():
    def llm(messages, task):
        return 'الإجابة النهائية: راجعت الموضوع وده اللي طلع معايا.'
    engine = ThinkingEngine(llm, samples=1)
    res = engine.think('قول لي رأيك في الموضوع ده بسرعة.')
    assert res.sources_count == 0
    assert 'لم تُفحص الإجابة ضد مصادر خارجية' in format_result(res)
