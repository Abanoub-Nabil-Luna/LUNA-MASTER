# -*- coding: utf-8 -*-
"""اختبارات بطاقة الرصد الموحّد (النظام 24) — عرض فقط، بكائن مزيف بلا psutil."""
import os
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6.QtWidgets import QApplication

from observability_panel import (
    ObservabilityCard,
    _FakeDiagnostics,
    _format_bytes,
    _format_secs,
    build_observability_card,
)

FAKE_SNAPSHOT = {
    'boot_seconds': 12.3,
    'page_events': [{'page': 'dashboard', 'seconds': 2.5, 'at': '10:00:00'}],
    'page_events_total': 3,
    'slowest_page': {'page': 'chat', 'seconds': 11.2, 'at': '10:01:00'},
    'resources': {
        'available': True,
        'health': {
            'cpu_percent': 42.0,
            'memory': {'total_bytes': 16 * 1024 ** 3, 'available_bytes': 6 * 1024 ** 3,
                       'used_bytes': 10 * 1024 ** 3, 'percent': 62.5},
        },
    },
    'anomalies': [
        {'kind': 'slow_page', 'page': 'chat', 'value': 11.2, 'threshold': 10.0,
         'note': 'صفحة chat تجاوزت 10 ثوانٍ.'},
        {'kind': 'high_cpu', 'value': 93.0, 'threshold': 90.0,
         'note': 'استخدام المعالج فوق 90%.'},
    ],
}


def _qapp():
    return QApplication.instance() or QApplication([])


def test_formatters():
    assert _format_secs(12.34) == '12.3 ث'
    assert _format_secs(75) == '1 د 15 ث'
    assert _format_secs(None) == '—'
    assert _format_bytes(10 * 1024 ** 3) == '10.0 ج.ب'
    assert _format_bytes('x') == '—'


def test_card_displays_snapshot():
    _qapp()
    card = build_observability_card(_FakeDiagnostics(snapshot=dict(FAKE_SNAPSHOT)))
    assert card.objectName() == 'card'
    assert '12.3' in card.boot_label.text()
    assert '42.0' in card.cpu_label.text()
    assert '10.0 ج.ب' in card.ram_label.text()
    assert '3' in card.pages_label.text()
    assert card.state_badge.text() == 'LIVE'
    assert card.anomaly_count() == 2
    texts = [card.anomaly_row(i).text() for i in range(card.anomaly_count())]
    assert any('chat' in t for t in texts)
    assert any('فوق 90' in t for t in texts)


def test_card_without_anomalies():
    _qapp()
    snapshot = dict(FAKE_SNAPSHOT)
    snapshot['anomalies'] = []
    card = ObservabilityCard()
    card.set_snapshot(snapshot)
    assert card.anomaly_count() == 0
    assert card.no_anomaly_label.isVisibleTo(card)
    assert 'لا شواذ' in card.no_anomaly_label.text()


def test_card_unavailable_on_error():
    _qapp()
    card = build_observability_card(_FakeDiagnostics(error=RuntimeError('boom')))
    assert card.state_badge.text() == 'OFF'
    assert 'غير متاح' in card.note_label.text()


def test_set_snapshot_refresh_cycle():
    _qapp()
    card = ObservabilityCard()
    card.set_snapshot({'boot_seconds': None, 'page_events': [], 'page_events_total': 0,
                      'slowest_page': None, 'resources': {'available': False}, 'anomalies': []})
    assert card.state_badge.text() == 'OFF'
    card.set_snapshot(dict(FAKE_SNAPSHOT))
    assert '12.3' in card.boot_label.text()
    assert card.anomaly_count() == 2
    assert not card.note_label.isVisibleTo(card)


def test_main_dashboard_wiring():
    src = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    assert src.count('build_observability_card') >= 2
    assert src.count('observability_card') >= 3
    assert 'dashboard_content_layout.addWidget(observability_card)' in src