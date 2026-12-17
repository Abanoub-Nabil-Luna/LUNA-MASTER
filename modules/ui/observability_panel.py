# -*- coding: utf-8 -*-
"""بطاقة الرصد الموحّد (النظام 24 — Observability Display).

تعرض مخرجات LunaSystemDiagnostics.observability_snapshot() في لوحة حالة VEIO
الرئيسية: زمن الإقلاع، أزمنة تحميل الصفحات، قراءة الموارد، والشواذ الإرشادية من
detect_anomalies(). قراءة فقط — لا قرارات ولا إجراءات.

الوحدة مكتفية ذاتيًا: أي كائن يوفّر observability_snapshot() يكفي لبناء البطاقة،
وتُختبر بكائن مزيف بلا psutil (بمنصة Qt offscreen في الاختبارات).
"""
from __future__ import annotations

import re
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QFrame, QHBoxLayout, QLabel, QVBoxLayout

from modules.ui.i18n import active_language, translate_text


def _tr(value: str) -> str:
    return translate_text(value, active_language())


def _format_anomaly_note(entry: dict) -> str:
    note = str(entry.get("note") or "")
    if note and active_language() == "en":
        match = re.fullmatch(r"صفحة (.+?) تجاوزت ([0-9]+(?:\.[0-9]+)?) (?:ثانية|ثوانٍ?|ثوان)\.", note)
        if match:
            return f"Page {match.group(1)} exceeded {match.group(2)} seconds."
    if note:
        return note
    return _tr(str(entry.get("kind") or "شاذ"))


def _format_bytes(value: Any) -> str:
    try:
        n = max(0.0, float(value))
    except (TypeError, ValueError):
        return '—'
    for unit in ('بايت', 'ك.ب', 'م.ب', 'ج.ب'):
        if n < 1024.0 or unit == 'ج.ب':
            return f'{n:.0f} {_tr(unit)}' if unit == 'بايت' else f'{n:.1f} {_tr(unit)}'
        n /= 1024.0
    return '—'


def _format_secs(value: Any) -> str:
    try:
        secs = float(value)
    except (TypeError, ValueError):
        return '—'
    if secs >= 60.0:
        minutes, rest = divmod(secs, 60.0)
        minute_unit = "m" if active_language() == "en" else "د"
        second_unit = "s" if active_language() == "en" else "ث"
        return f'{int(minutes)} {minute_unit} {rest:.0f} {second_unit}'
    second_unit = "s" if active_language() == "en" else "ث"
    return f'{secs:.1f} {second_unit}'


class ObservabilityCard(QFrame):
    """بطاقة عرض لقطة المراقبة الموحدة والشواذ — تحديث يدوي عبر set_snapshot/refresh."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('card')
        self._diagnostics = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(19, 17, 19, 17)
        lay.setSpacing(8)

        header_row = QHBoxLayout(); header_row.setSpacing(11)
        icon_tile = QLabel('◉'); icon_tile.setObjectName('cardIcon'); icon_tile.setAlignment(Qt.AlignCenter); icon_tile.setFixedSize(40, 40)
        title = QLabel(_tr('الرصد وحالة النظام')); title.setObjectName('cardTitle')
        self.state_badge = QLabel('OFF'); self.state_badge.setObjectName('cardState'); self.state_badge.setAlignment(Qt.AlignCenter)
        self.state_badge.setProperty('active', False)
        header_row.addWidget(icon_tile, 0, Qt.AlignTop); header_row.addWidget(title, 1); header_row.addWidget(self.state_badge, 0, Qt.AlignTop)
        lay.addLayout(header_row)

        desc = QLabel(_tr('سجل مراقبة موحّد: الإقلاع، أزمنة الصفحات، الموارد، والشواذ الإرشادية — قراءة فقط.'))
        desc.setObjectName('cardDescription'); desc.setWordWrap(True)
        lay.addWidget(desc)

        grid = QGridLayout(); grid.setHorizontalSpacing(18); grid.setVerticalSpacing(4)
        self.boot_label = QLabel('—'); self.boot_label.setObjectName('obsBoot')
        self.cpu_label = QLabel('—'); self.cpu_label.setObjectName('obsCpu')
        self.ram_label = QLabel('—'); self.ram_label.setObjectName('obsRam')
        self.pages_label = QLabel('—'); self.pages_label.setObjectName('obsPages')
        for label in (self.boot_label, self.cpu_label, self.ram_label, self.pages_label):
            label.setWordWrap(True)
        grid.addWidget(self.boot_label, 0, 0); grid.addWidget(self.cpu_label, 0, 1)
        grid.addWidget(self.ram_label, 1, 0); grid.addWidget(self.pages_label, 1, 1)
        lay.addLayout(grid)

        self.note_label = QLabel(''); self.note_label.setObjectName('obsNote'); self.note_label.setWordWrap(True)
        self.note_label.setVisible(False)
        lay.addWidget(self.note_label)

        self.collection_label = QLabel(''); self.collection_label.setObjectName('obsCollection'); self.collection_label.setWordWrap(True)
        self.collection_label.setVisible(False)
        lay.addWidget(self.collection_label)

        self.anomalies_title = QLabel(_tr('شواذ إرشادية')); self.anomalies_title.setObjectName('obsAnomaliesTitle')
        self.anomalies_title.setVisible(False)
        lay.addWidget(self.anomalies_title)
        self.anomalies_box = QVBoxLayout(); self.anomalies_box.setSpacing(3)
        lay.addLayout(self.anomalies_box)
        self.no_anomaly_label = QLabel(_tr('لا شواذ مرصودة حاليًا.')); self.no_anomaly_label.setObjectName('obsNoAnomalies')
        lay.addWidget(self.no_anomaly_label)
        lay.addStretch(1)

    # ----- تحديث العرض -----------------------------------------------------
    def set_snapshot(self, snapshot: Any) -> None:
        if not isinstance(snapshot, dict):
            self.set_unavailable()
            return
        resources = snapshot.get('resources') or {}
        health = (resources.get('health') or {}) if resources.get('available') else {}
        memory = health.get('memory') or {}
        boot = snapshot.get('boot_seconds')
        pages_total = snapshot.get('page_events_total') or 0
        slowest = snapshot.get('slowest_page') or {}
        anomalies = snapshot.get('anomalies') or []

        self.boot_label.setText(_tr("الإقلاع: ") + _format_secs(boot))
        cpu = health.get('cpu_percent')
        self.cpu_label.setText(_tr("المعالج: ") + (f"{cpu}%" if isinstance(cpu, (int, float)) else "—"))
        used = memory.get('used_bytes'); total = memory.get('total_bytes'); pct = memory.get('percent')
        if isinstance(used, (int, float)) and isinstance(total, (int, float)) and total > 0:
            ram = _tr("الذاكرة: ") + f"{_format_bytes(used)} / {_format_bytes(total)}"
            if isinstance(pct, (int, float)):
                ram += f' ({pct}%)'
            self.ram_label.setText(ram)
        else:
            self.ram_label.setText(_tr("الذاكرة: —"))
        pages_text = _tr("الصفحات: ") + f"{pages_total}" + _tr(" تحميل")
        if slowest.get('page'):
            pages_text += _tr(" — أبطأها ") + f"{slowest.get('page')} {_format_secs(slowest.get('seconds'))}"
        self.pages_label.setText(pages_text)

        has_data = boot is not None or pages_total > 0 or bool(resources.get('available'))
        self._set_state('LIVE' if has_data else 'OFF')
        if not has_data:
            self.note_label.setText(_tr('لا بيانات رصد بعد — تُملأ مع استعمال التطبيق.'))
        self.note_label.setVisible(not has_data)

        self._render_collection(snapshot.get('collection'))
        self._render_anomalies(anomalies)

    def set_unavailable(self, reason: str = "") -> None:
        self._set_state('OFF')
        self.note_label.setText(_tr('الرصد غير متاح الآن') + (f' ({reason})' if reason else '') + '.')
        self.note_label.setVisible(True)
        self.collection_label.setVisible(False)
        self.boot_label.setText(_tr("الإقلاع: —")); self.cpu_label.setText(_tr("المعالج: —"))
        self.ram_label.setText(_tr("الذاكرة: —")); self.pages_label.setText(_tr("الصفحات: —"))
        self._render_anomalies([])

    def refresh(self) -> None:
        if self._diagnostics is None:
            return
        try:
            self.set_snapshot(self._diagnostics.observability_snapshot())
        except Exception as exc:
            self.set_unavailable(reason=type(exc).__name__)

    # ----- داخلية ----------------------------------------------------------
    def _set_state(self, text: str) -> None:
        self.state_badge.setText(text)
        self.state_badge.setProperty('active', text not in ('OFF', ''))

    def _render_collection(self, collection: Any) -> None:
        """يعرض حالة سجل الجمع الموحد (أحداث، قراءات موارد، حالة الحفظ) إن توفر."""
        if not isinstance(collection, dict) or not collection.get('available'):
            self.collection_label.setVisible(False)
            return
        try:
            events = int((collection.get('stats') or {}).get('events') or 0)
            samples = int(collection.get('resource_samples') or 0)
        except (TypeError, ValueError):
            self.collection_label.setVisible(False)
            return
        persist = collection.get('persist') or {}
        ok = bool(persist.get('ok')) if isinstance(persist, dict) else False
        state = _tr('يعمل') if ok else _tr('معطل')
        self.collection_label.setText(
            _tr('السجل الموحد: ') + str(events) + _tr(' حدثًا • ')
            + str(samples) + _tr(' قراءة موارد • الحفظ ') + state)
        self.collection_label.setVisible(True)

    def _render_anomalies(self, anomalies: Any) -> None:
        while self.anomalies_box.count():
            item = self.anomalies_box.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        rows = [a for a in (anomalies or []) if isinstance(a, dict)]
        if rows:
            self.no_anomaly_label.setVisible(False)
            self.anomalies_title.setVisible(True)
            for entry in rows[:10]:
                row = QLabel("⚠ " + _format_anomaly_note(entry))
                row.setObjectName('obsAnomaly'); row.setWordWrap(True)
                self.anomalies_box.addWidget(row)
        else:
            self.no_anomaly_label.setVisible(True)
            self.anomalies_title.setVisible(False)

    def anomaly_count(self) -> int:
        return sum(1 for i in range(self.anomalies_box.count()) if self.anomalies_box.itemAt(i).widget() is not None)

    def anomaly_row(self, index: int) -> QLabel:
        widgets = [self.anomalies_box.itemAt(i).widget() for i in range(self.anomalies_box.count())]
        widgets = [w for w in widgets if w is not None]
        return widgets[index]


def build_observability_card(diagnostics: Any) -> ObservabilityCard:
    """يبني البطاقة ويملؤها من diagnostics.observability_snapshot() — بلا استثناءات خارجية."""
    card = ObservabilityCard()
    card._diagnostics = diagnostics
    try:
        snapshot = diagnostics.observability_snapshot()
    except Exception as exc:
        card.set_unavailable(reason=type(exc).__name__)
    else:
        card.set_snapshot(snapshot if isinstance(snapshot, dict) else {})
    return card


class _FakeDiagnostics:
    """كائن اختبار: لقطة ثابتة بلا psutil — يكفي عقد observability_snapshot."""

    def __init__(self, snapshot=None, error: Exception | None = None):
        self._snapshot = snapshot
        self._error = error

    def observability_snapshot(self):
        if self._error is not None:
            raise self._error
        return self._snapshot


def _run() -> int:
    """فحص ذاتي بلا عرض: offscreen + كائن مزيف، يطبع النتيجة."""
    import os
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    snapshot = {
        'boot_seconds': 12.3,
        'page_events': [{'page': 'dashboard', 'seconds': 2.5, 'at': '10:00:00'}],
        'page_events_total': 3,
        'slowest_page': {'page': 'chat', 'seconds': 11.2, 'at': '10:01:00'},
        'resources': {'available': True, 'health': {'cpu_percent': 42.0, 'memory': {'total_bytes': 16 * 1024 ** 3, 'available_bytes': 6 * 1024 ** 3, 'used_bytes': 10 * 1024 ** 3, 'percent': 62.5}}},
        'anomalies': [{'kind': 'slow_page', 'page': 'chat', 'value': 11.2, 'threshold': 10.0, 'note': 'صفحة chat تجاوزت 10 ثوانٍ.'}],
    }
    card = build_observability_card(_FakeDiagnostics(snapshot=snapshot))
    checks = {
        'boot_displayed': '12.3' in card.boot_label.text(),
        'cpu_displayed': '42.0' in card.cpu_label.text(),
        'anomaly_displayed': card.anomaly_count() == 1 and 'chat' in card.anomaly_row(0).text(),
        'state_live': card.state_badge.text() == 'LIVE',
    }
    print('observability_panel self-check:', checks)
    return 0 if all(checks.values()) else 1


if __name__ == '__main__':
    raise SystemExit(_run())