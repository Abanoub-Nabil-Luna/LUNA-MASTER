"""اختبارات لوحة استرجاع الأرشيف ومراجعة مرشحي الاحتفاظ — نظام #49."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
pytest.importorskip('PySide6')

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
for candidate in (str(ROOT), str(CORE), str(ROOT / "modules" / "ui")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from PySide6.QtWidgets import QApplication  # noqa: E402

from retention_review_panel import (  # noqa: E402
    ALLOWED_KEYS,
    RetentionReviewPanel,
    build_retention_review_panel,
    describe_history,
    format_candidate,
)

CANDIDATE = {'path': 'C:/docs/a.txt', 'name': 'a.txt',
             'indexed_at': '2026-01-01T00:00:00+00:00', 'tags': ['مرفقات']}


class _FakeIndex:
    def __init__(self):
        self.decisions = []

    def pending_retention_candidates(self, *, older_than_days, tags=None):
        if self.decisions:
            return []
        return [dict(CANDIDATE)]

    def record_retention_decision(self, path, decision, *, note=None):
        self.decisions.append({"path": path, "decision": decision, "note": note})
        return {"status": "recorded", "decision": decision}

    def retention_history(self, path):
        return [{"decision": d["decision"], "note": d["note"],
                 "decided_at": "2026-01-02T00:00:00+00:00"}
                for d in self.decisions if d["path"] == path]


class _FakeService:
    def __init__(self, index, *, raise_index=False, raise_list=False):
        self._index = index
        self._raise_index = raise_index
        self._raise_list = raise_list
        self.search_calls = []

    def archive_index(self):
        if self._raise_index:
            raise RuntimeError("gate closed")
        return self._index

    def archive_retention_days(self):
        return 30

    def list_archived(self, query="", tag=None):
        self.search_calls.append((query, tag))
        if self._raise_list:
            raise RuntimeError("gate closed")
        return [dict(CANDIDATE)]


def _ensure_qapp():
    if QApplication.instance() is None:
        QApplication([])


def test_format_candidate_shows_name_time_tags_path():
    text = format_candidate(CANDIDATE)
    assert 'a.txt' in text and 'C:/docs/a.txt' in text
    assert 'مرفقات' in text and '2026-01-01' in text


def test_format_candidate_defaults_for_missing_fields():
    text = format_candidate({'path': ''})
    assert 'بدون اسم' in text and 'بلا وسوم' in text


def test_describe_history_formats_decisions_and_notes():
    empty = describe_history([])
    assert 'لا قرارات سابقة' in empty
    text = describe_history([{'decision': 'keep', 'note': 'مهم',
                              'decided_at': '2026-01-02T00:00:00+00:00'}])
    assert 'احتفظ' in text and 'مهم' in text and '2026-01-02' in text


def test_allowed_keys_match_archive_index_contract():
    assert ALLOWED_KEYS == ('keep', 'archive', 'delete_approved', 'dismiss')


def test_panel_lists_pending_candidates_and_records_decision():
    _ensure_qapp()
    fake_index = _FakeIndex()
    panel = build_retention_review_panel(None, _FakeService(fake_index))
    assert panel.candidates_list.count() == 1
    assert 'معلّقون' in panel.status_label.text()
    panel.candidates_list.setCurrentRow(0)
    assert 'لا قرارات سابقة' in panel.history_view.toPlainText()
    panel.note_box.setText('ملف مهم')
    panel.record_decision('keep')
    assert len(fake_index.decisions) == 1
    assert fake_index.decisions[0]['decision'] == 'keep'
    assert fake_index.decisions[0]['note'] == 'ملف مهم'
    assert 'وُثّق القرار' in panel.status_label.text()
    assert 'احتفظ' in panel.history_view.toPlainText()


def test_panel_rejects_decision_without_selection():
    _ensure_qapp()
    fake_index = _FakeIndex()
    panel = RetentionReviewPanel(_FakeService(fake_index))
    panel.candidates_list.clear()
    panel.record_decision('keep')
    assert 'اختر مرشحًا' in panel.status_label.text()
    assert fake_index.decisions == []


def test_panel_rejects_unknown_decision_key():
    _ensure_qapp()
    fake_index = _FakeIndex()
    panel = RetentionReviewPanel(_FakeService(fake_index))
    panel.candidates_list.setCurrentRow(0)
    panel.record_decision('explode')
    assert 'قرار غير معروف' in panel.status_label.text()
    assert fake_index.decisions == []


def test_panel_search_uses_gated_service_and_reports_results():
    _ensure_qapp()
    service = _FakeService(_FakeIndex())
    panel = RetentionReviewPanel(service)
    panel.search_box.setText('محاضرة')
    panel.tag_box.setText('مرفقات')
    panel.run_search()
    assert service.search_calls == [("محاضرة", "مرفقات")]
    assert 'a.txt' in panel.results_list.item(0).text()


def test_panel_failsafe_when_service_raises():
    _ensure_qapp()
    panel = RetentionReviewPanel(_FakeService(_FakeIndex(), raise_index=True, raise_list=True))
    assert 'تعذر جلب المرشحين' in panel.status_label.text()
    panel.run_search()
    assert 'تعذر الاسترجاع' in panel.status_label.text()


def test_panel_builds_on_real_group_thirteen_service(tmp_path):
    _ensure_qapp()
    from loky_group13 import GroupThirteenServices
    service = GroupThirteenServices(tmp_path)
    try:
        panel = build_retention_review_panel(None, service)
        assert 'اختر مرشحًا' in panel.status_label.text() or 'اكتب عددًا' in panel.status_label.text()
        panel.run_search()
        assert 'لا نتائج' in panel.results_list.item(0).text()
    finally:
        service.close()


def test_main_py_wires_panel_into_smart_archive_page():
    source = (ROOT / 'main.py').read_text(encoding='utf-8')
    assert 'from retention_review_panel import build_retention_review_panel' in source
    assert 'build_retention_review_panel(dialog, GROUP_THIRTEEN)' in source
