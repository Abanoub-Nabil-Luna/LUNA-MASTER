"""اختبارات بطاقة إحصاءات تعلّم التصحيحات — نظام #10 evolution_personalization."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip('PySide6')

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'modules' / 'ui'))

from correction_stats_card import (  # noqa: E402
    UNAVAILABLE_TEXT,
    build_correction_stats_label,
    format_correction_stats,
)

from PySide6.QtWidgets import QApplication  # noqa: E402

STATS = {'pairs': 7, 'threshold': 0.8, 'refused_secrets': 2,
         'max_pairs': 2000, 'memory_bound': True}


class _FakeHub:
    def __init__(self, stats=None, fail=False):
        self._stats = dict(stats or {})
        self._fail = fail
        self.calls = 0

    def correction_stats(self):
        self.calls += 1
        if self._fail:
            raise RuntimeError('correction learner unavailable')
        return dict(self._stats)


def test_format_reports_counts_and_binding():
    text = format_correction_stats(STATS)
    assert '7 / 2000' in text
    assert 'عتبة الثقة: 0.80' in text
    assert 'أسرار مرفوضة: 2' in text
    assert 'مرتبط بالذاكرة المشروعة: نعم' in text


def test_format_defaults_when_missing_keys():
    text = format_correction_stats({})
    assert '0 / 0' in text
    assert 'مرتبط بالذاكرة المشروعة: لا' in text


def _ensure_qapp():
    if QApplication.instance() is None:
        QApplication([])


def test_label_shows_live_stats():
    _ensure_qapp()
    hub = _FakeHub(STATS)
    label = build_correction_stats_label(hub)
    assert label.objectName() == 'correctionStatsLabel'
    assert label.wordWrap() is True
    assert hub.calls == 1
    assert '7 / 2000' in label.text()
    label.refresh_from(hub)
    assert hub.calls == 2


def test_label_failure_shows_unavailable():
    _ensure_qapp()
    label = build_correction_stats_label(_FakeHub(fail=True))
    assert label.text() == UNAVAILABLE_TEXT


def test_label_without_hub_shows_unavailable():
    _ensure_qapp()
    label = build_correction_stats_label(None)
    assert label.text() == UNAVAILABLE_TEXT


def test_main_py_wires_card_into_extra_center():
    root = Path(__file__).resolve().parents[1]
    source = (root / 'main.py').read_text(encoding='utf-8')
    assert 'from correction_stats_card import build_correction_stats_label' in source
    assert 'build_correction_stats_label(EXTRA_HUB)' in source
    assert 'root.addWidget(correction_stats_label)' in source
