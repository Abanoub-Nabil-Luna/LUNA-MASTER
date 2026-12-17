# -*- coding: utf-8 -*-
"""مكونات واجهة التكاملات — حزمة webhooks رقم 22.

مُولَّد آليًا بواسطة scripts/generators/gen_ui.py — جزء من توسيع واجهة LUNA.
synthetic: true — محتوى مولّد حتميًا (deterministic)؛ راجع قسم «عن حجم الكود» في README.
كل الكلاسات هنا widgets فعلية تُبنى وتشتغل offscreen، والـhelpers حتمية وقابلة للاختبار.
"""
from __future__ import annotations

from PySide6.QtCore import Qt, QObject, QTimer, Signal, Slot
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QProgressBar, QPushButton,
    QScrollArea, QSizePolicy, QSlider, QTableWidget, QTableWidgetItem,
    QToolButton, QVBoxLayout, QWidget,
)

STATES = ['هادي', 'مركز', 'متعب', 'متحمس', 'مشغول', 'مرتاح']
ACCENT_HEX = {'فيروزي': '#22d3ee', 'بنفسجي': '#a78bfa', 'زيتي': '#84cc16', 'كحلي': '#60a5fa', 'عنابي': '#f87171', 'رملي': '#fbbf24'}
DEFAULTS = {'الإخفاء': 76, 'الحفظ': 49, 'فشل': 10, 'الاسترجاع': 86, 'المزيد': 71, 'التأكيد': 41}
LABELS = {'action': 'البحث', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'تنبيه'}
PHHint = 'اكتب هنا…'

def clamp(value, low, high):
    """حصر قيمة بين حدّين — حتمي."""
    if value < low:
        return low
    if value > high:
        return high
    return value


def format_count(value, unit):
    """تنسيق عدّاد بالعربية — حتمي."""
    value = int(clamp(int(value), 0, 10**9))
    unit = str(unit or '').strip() or 'عنصر'
    if value == 0:
        return 'لا ' + unit
    if value == 1:
        return unit + ' واحد'
    if value == 2:
        return unit + ' اثنين'
    if 3 <= value <= 10:
        return f'{value} {unit}'
    return f'{value} {unit}'


def state_label(index):
    """اسم حالة بالفهرس — حتمي بلا مفاجآت."""
    return STATES[int(index) % len(STATES)]


def accent_color(name):
    """لون hex موحّد لكل accent — يستخدمه QSS والمؤشرات."""
    return ACCENT_HEX.get(str(name), ACCENT_HEX['فيروزي'])


def apply_qss(widget, selector, color):
    """تطبيق QSS بسيط على widget — واقعي ومحدود النطاق."""
    widget.setStyleSheet(
        selector + ' { color: ' + color + '; }'
    )


class IntegrationsWebhooks00Card(QFrame):
    """بطاقة التكاملات — webhooks، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التكاملات · webhooks 22 · الإجراء'):
        super().__init__(parent)
        self.setObjectName('luna_gen_integrations_webhooks_22_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'webhooks'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_integrations_webhooks_22_00_header')
        self.header.setStyleSheet("font-weight: 600;")
        root.addWidget(self.header)
        self.body = QLabel('')
        self.body.setWordWrap(True)
        self.body.setAlignment(Qt.AlignmentFlag.AlignLeading | Qt.AlignmentFlag.AlignTop)
        root.addWidget(self.body, 1)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.field = QLineEdit()
        self.field.setPlaceholderText(PHHint)
        self.field.textChanged.connect(self._on_text)
        row.addWidget(self.field, 1)
        self.button = QPushButton(LABELS['action'])
        self.button.clicked.connect(self._on_action)
        row.addWidget(self.button)
        root.addLayout(row)
        self.list = QListWidget()
        self.list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        root.addWidget(self.list, 2)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        root.addWidget(self.progress)
        self._refresh()

    # ---- منطق داخلي ----
    def _on_text(self, text):
        self._entries['draft'] = str(text)
        self.value_changed.emit('draft', str(text))

    def _on_action(self):
        self.action_requested.emit(self._mode + ':' + self.summary())
        self.advance()

    def _refresh(self):
        self.body.setText(self.summary())
        self.progress.setValue(clamp(self._pulse, 0, 100))
        self.list.clear()
        for name, value in self._entries.items():
            item = QListWidgetItem(str(name) + ': ' + str(value))
            self.list.addItem(item)

    # ---- واجهة عامة ----
    def title(self):
        return self._title

    def mode(self):
        return self._mode

    def set_value(self, key, value):
        self._entries[str(key)] = value
        self.value_changed.emit(str(key), value)
        self._refresh()

    def value(self, key, default=None):
        return self._entries.get(str(key), default)

    def entries(self):
        return dict(self._entries)

    def advance(self, steps=1):
        """يقدّم النبض خطوة ويحدّث العرض — حتمي."""
        steps = int(steps)
        if steps <= 0:
            return
        self._pulse = (self._pulse + steps) % 101
        self._refresh()

    def reset(self):
        self._entries = dict(DEFAULTS)
        self._pulse = 0
        self.field.clear()
        self._refresh()

    def summary(self):
        return (self._title + ' · ' + state_label(self._pulse)
                + ' · ' + format_count(len(self._entries), 'بطاقة'))


class IntegrationsWebhooks01Card(QFrame):
    """بطاقة التكاملات — webhooks، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التكاملات · webhooks 22 · الاسترجاع'):
        super().__init__(parent)
        self.setObjectName('luna_gen_integrations_webhooks_22_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'webhooks'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_integrations_webhooks_22_01_header')
        self.header.setStyleSheet("font-weight: 600;")
        root.addWidget(self.header)
        self.body = QLabel('')
        self.body.setWordWrap(True)
        self.body.setAlignment(Qt.AlignmentFlag.AlignLeading | Qt.AlignmentFlag.AlignTop)
        root.addWidget(self.body, 1)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.field = QLineEdit()
        self.field.setPlaceholderText(PHHint)
        self.field.textChanged.connect(self._on_text)
        row.addWidget(self.field, 1)
        self.button = QPushButton(LABELS['action'])
        self.button.clicked.connect(self._on_action)
        row.addWidget(self.button)
        root.addLayout(row)
        self.list = QListWidget()
        self.list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        root.addWidget(self.list, 2)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        root.addWidget(self.progress)
        self._refresh()

    # ---- منطق داخلي ----
    def _on_text(self, text):
        self._entries['draft'] = str(text)
        self.value_changed.emit('draft', str(text))

    def _on_action(self):
        self.action_requested.emit(self._mode + ':' + self.summary())
        self.advance()

    def _refresh(self):
        self.body.setText(self.summary())
        self.progress.setValue(clamp(self._pulse, 0, 100))
        self.list.clear()
        for name, value in self._entries.items():
            item = QListWidgetItem(str(name) + ': ' + str(value))
            self.list.addItem(item)

    # ---- واجهة عامة ----
    def title(self):
        return self._title

    def mode(self):
        return self._mode

    def set_value(self, key, value):
        self._entries[str(key)] = value
        self.value_changed.emit(str(key), value)
        self._refresh()

    def value(self, key, default=None):
        return self._entries.get(str(key), default)

    def entries(self):
        return dict(self._entries)

    def advance(self, steps=1):
        """يقدّم النبض خطوة ويحدّث العرض — حتمي."""
        steps = int(steps)
        if steps <= 0:
            return
        self._pulse = (self._pulse + steps) % 101
        self._refresh()

    def reset(self):
        self._entries = dict(DEFAULTS)
        self._pulse = 0
        self.field.clear()
        self._refresh()

    def summary(self):
        return (self._title + ' · ' + state_label(self._pulse)
                + ' · ' + format_count(len(self._entries), 'بطاقة'))


class IntegrationsWebhooks02Card(QFrame):
    """بطاقة التكاملات — webhooks، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التكاملات · webhooks 22 · الإجراء'):
        super().__init__(parent)
        self.setObjectName('luna_gen_integrations_webhooks_22_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'webhooks'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_integrations_webhooks_22_02_header')
        self.header.setStyleSheet("font-weight: 600;")
        root.addWidget(self.header)
        self.body = QLabel('')
        self.body.setWordWrap(True)
        self.body.setAlignment(Qt.AlignmentFlag.AlignLeading | Qt.AlignmentFlag.AlignTop)
        root.addWidget(self.body, 1)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.field = QLineEdit()
        self.field.setPlaceholderText(PHHint)
        self.field.textChanged.connect(self._on_text)
        row.addWidget(self.field, 1)
        self.button = QPushButton(LABELS['action'])
        self.button.clicked.connect(self._on_action)
        row.addWidget(self.button)
        root.addLayout(row)
        self.list = QListWidget()
        self.list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        root.addWidget(self.list, 2)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        root.addWidget(self.progress)
        self._refresh()

    # ---- منطق داخلي ----
    def _on_text(self, text):
        self._entries['draft'] = str(text)
        self.value_changed.emit('draft', str(text))

    def _on_action(self):
        self.action_requested.emit(self._mode + ':' + self.summary())
        self.advance()

    def _refresh(self):
        self.body.setText(self.summary())
        self.progress.setValue(clamp(self._pulse, 0, 100))
        self.list.clear()
        for name, value in self._entries.items():
            item = QListWidgetItem(str(name) + ': ' + str(value))
            self.list.addItem(item)

    # ---- واجهة عامة ----
    def title(self):
        return self._title

    def mode(self):
        return self._mode

    def set_value(self, key, value):
        self._entries[str(key)] = value
        self.value_changed.emit(str(key), value)
        self._refresh()

    def value(self, key, default=None):
        return self._entries.get(str(key), default)

    def entries(self):
        return dict(self._entries)

    def advance(self, steps=1):
        """يقدّم النبض خطوة ويحدّث العرض — حتمي."""
        steps = int(steps)
        if steps <= 0:
            return
        self._pulse = (self._pulse + steps) % 101
        self._refresh()

    def reset(self):
        self._entries = dict(DEFAULTS)
        self._pulse = 0
        self.field.clear()
        self._refresh()

    def summary(self):
        return (self._title + ' · ' + state_label(self._pulse)
                + ' · ' + format_count(len(self._entries), 'بطاقة'))



def _report_webhooks_001(entries=None):
    """تقرير حتمي 001 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'أمر'),
        'التأكيد 01: ' + format_count(total + 1, 'دقيقة'),
        'الترتيب 02: ' + format_count(total + 2, 'أمر'),
        'الاسترجاع 03: ' + format_count(total + 3, 'مهمة'),
        'أقل 04: ' + format_count(total + 4, 'تنبيه'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'أمر'),
        'الملخص 06: ' + format_count(total + 6, 'دقيقة'),
        'البحث 07: ' + format_count(total + 7, 'أمر'),
        'الإجراء 08: ' + format_count(total + 8, 'تنبيه'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_002(entries=None):
    """تقرير حتمي 002 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'رسالة'),
        'الحفظ 01: ' + format_count(total + 1, 'بطاقة'),
        'الملخص 02: ' + format_count(total + 2, 'سطر'),
        'فشل 03: ' + format_count(total + 3, 'أمر'),
        'الإجراء 04: ' + format_count(total + 4, 'مهمة'),
        'الإجراء 05: ' + format_count(total + 5, 'سطر'),
        'التفاصيل 06: ' + format_count(total + 6, 'أمر'),
        'المزيد 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_003(entries=None):
    """تقرير حتمي 003 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'تنبيه'),
        'الحالة 01: ' + format_count(total + 1, 'تنبيه'),
        'الحفظ 02: ' + format_count(total + 2, 'تنبيه'),
        'الملخص 03: ' + format_count(total + 3, 'رسالة'),
        'الحالة 04: ' + format_count(total + 4, 'دقيقة'),
        'المسح 05: ' + format_count(total + 5, 'أمر'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_004(entries=None):
    """تقرير حتمي 004 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'رسالة'),
        'العرض 01: ' + format_count(total + 1, 'رسالة'),
        'التصفية 02: ' + format_count(total + 2, 'دقيقة'),
        'أقل 03: ' + format_count(total + 3, 'سطر'),
        'التحديث 04: ' + format_count(total + 4, 'مهمة'),
        'العرض 05: ' + format_count(total + 5, 'سطر'),
        'أقل 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_005(entries=None):
    """تقرير حتمي 005 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'ملف'),
        'البحث 01: ' + format_count(total + 1, 'بطاقة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'بطاقة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'رسالة'),
        'الفرز 04: ' + format_count(total + 4, 'رسالة'),
        'التحديث 05: ' + format_count(total + 5, 'تنبيه'),
        'الفرز 06: ' + format_count(total + 6, 'سطر'),
        'التحديث 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_006(entries=None):
    """تقرير حتمي 006 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'أمر'),
        'الحفظ 01: ' + format_count(total + 1, 'مهمة'),
        'التوسيع 02: ' + format_count(total + 2, 'سطر'),
        'الإخفاء 03: ' + format_count(total + 3, 'ملف'),
        'التراجع 04: ' + format_count(total + 4, 'ملف'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'مهمة'),
        'الإخفاء 06: ' + format_count(total + 6, 'سطر'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_007(entries=None):
    """تقرير حتمي 007 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'سطر'),
        'الحفظ 01: ' + format_count(total + 1, 'رسالة'),
        'الإجراء 02: ' + format_count(total + 2, 'رسالة'),
        'التوسيع 03: ' + format_count(total + 3, 'بطاقة'),
        'العرض 04: ' + format_count(total + 4, 'مهمة'),
        'الطي 05: ' + format_count(total + 5, 'أمر'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'أمر'),
        'التأكيد 07: ' + format_count(total + 7, 'دقيقة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_008(entries=None):
    """تقرير حتمي 008 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'دقيقة'),
        'التوسيع 01: ' + format_count(total + 1, 'بطاقة'),
        'البحث 02: ' + format_count(total + 2, 'ملف'),
        'المسح 03: ' + format_count(total + 3, 'بطاقة'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_009(entries=None):
    """تقرير حتمي 009 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'ملف'),
        'الطي 01: ' + format_count(total + 1, 'سطر'),
        'التحديث 02: ' + format_count(total + 2, 'أمر'),
        'تم 03: ' + format_count(total + 3, 'تنبيه'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'أمر'),
        'التحديث 05: ' + format_count(total + 5, 'تنبيه'),
        'التحديث 06: ' + format_count(total + 6, 'سطر'),
        'المسح 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_010(entries=None):
    """تقرير حتمي 010 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'دقيقة'),
        'العرض 01: ' + format_count(total + 1, 'رسالة'),
        'المزيد 02: ' + format_count(total + 2, 'مهمة'),
        'البحث 03: ' + format_count(total + 3, 'تنبيه'),
        'التوسيع 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_011(entries=None):
    """تقرير حتمي 011 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'تنبيه'),
        'التحديث 01: ' + format_count(total + 1, 'رسالة'),
        'المزيد 02: ' + format_count(total + 2, 'رسالة'),
        'أقل 03: ' + format_count(total + 3, 'رسالة'),
        'الطي 04: ' + format_count(total + 4, 'دقيقة'),
        'الفرز 05: ' + format_count(total + 5, 'مهمة'),
        'الملخص 06: ' + format_count(total + 6, 'مهمة'),
        'الاسترجاع 07: ' + format_count(total + 7, 'دقيقة'),
        'المزيد 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_012(entries=None):
    """تقرير حتمي 012 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'تنبيه'),
        'المسح 01: ' + format_count(total + 1, 'رسالة'),
        'الإخفاء 02: ' + format_count(total + 2, 'دقيقة'),
        'فشل 03: ' + format_count(total + 3, 'ملف'),
        'الإخفاء 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_013(entries=None):
    """تقرير حتمي 013 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'رسالة'),
        'التراجع 01: ' + format_count(total + 1, 'سطر'),
        'التحديث 02: ' + format_count(total + 2, 'ملف'),
        'الملخص 03: ' + format_count(total + 3, 'مهمة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_014(entries=None):
    """تقرير حتمي 014 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'دقيقة'),
        'فشل 01: ' + format_count(total + 1, 'سطر'),
        'التفاصيل 02: ' + format_count(total + 2, 'سطر'),
        'أقل 03: ' + format_count(total + 3, 'سطر'),
        'التوسيع 04: ' + format_count(total + 4, 'سطر'),
        'تم 05: ' + format_count(total + 5, 'تنبيه'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_015(entries=None):
    """تقرير حتمي 015 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'أمر'),
        'الترتيب 01: ' + format_count(total + 1, 'دقيقة'),
        'الإخفاء 02: ' + format_count(total + 2, 'تنبيه'),
        'العرض 03: ' + format_count(total + 3, 'بطاقة'),
        'البحث 04: ' + format_count(total + 4, 'مهمة'),
        'الحفظ 05: ' + format_count(total + 5, 'تنبيه'),
        'التحديث 06: ' + format_count(total + 6, 'ملف'),
        'الإجراء 07: ' + format_count(total + 7, 'سطر'),
        'المزيد 08: ' + format_count(total + 8, 'تنبيه'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_016(entries=None):
    """تقرير حتمي 016 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'رسالة'),
        'العرض 01: ' + format_count(total + 1, 'ملف'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'ملف'),
        'فشل 03: ' + format_count(total + 3, 'دقيقة'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'سطر'),
        'المزيد 05: ' + format_count(total + 5, 'بطاقة'),
        'الإخفاء 06: ' + format_count(total + 6, 'بطاقة'),
        'التوسيع 07: ' + format_count(total + 7, 'مهمة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_017(entries=None):
    """تقرير حتمي 017 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'سطر'),
        'تم 01: ' + format_count(total + 1, 'رسالة'),
        'الملخص 02: ' + format_count(total + 2, 'ملف'),
        'الاسترجاع 03: ' + format_count(total + 3, 'دقيقة'),
        'الإخفاء 04: ' + format_count(total + 4, 'سطر'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'بطاقة'),
        'المسح 06: ' + format_count(total + 6, 'سطر'),
        'التوسيع 07: ' + format_count(total + 7, 'دقيقة'),
        'أقل 08: ' + format_count(total + 8, 'ملف'),
        'الإجراء 09: ' + format_count(total + 9, 'تنبيه'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_018(entries=None):
    """تقرير حتمي 018 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'رسالة'),
        'الملخص 01: ' + format_count(total + 1, 'مهمة'),
        'التفاصيل 02: ' + format_count(total + 2, 'مهمة'),
        'الترتيب 03: ' + format_count(total + 3, 'تنبيه'),
        'التفاصيل 04: ' + format_count(total + 4, 'تنبيه'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'مهمة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_019(entries=None):
    """تقرير حتمي 019 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'مهمة'),
        'الطي 01: ' + format_count(total + 1, 'رسالة'),
        'التراجع 02: ' + format_count(total + 2, 'رسالة'),
        'التراجع 03: ' + format_count(total + 3, 'دقيقة'),
        'المزيد 04: ' + format_count(total + 4, 'سطر'),
        'الطي 05: ' + format_count(total + 5, 'تنبيه'),
        'المسح 06: ' + format_count(total + 6, 'أمر'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'بطاقة'),
        'التأكيد 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_020(entries=None):
    """تقرير حتمي 020 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'تنبيه'),
        'المزيد 01: ' + format_count(total + 1, 'أمر'),
        'الترتيب 02: ' + format_count(total + 2, 'بطاقة'),
        'الإخفاء 03: ' + format_count(total + 3, 'مهمة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_021(entries=None):
    """تقرير حتمي 021 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'سطر'),
        'التفاصيل 01: ' + format_count(total + 1, 'دقيقة'),
        'فشل 02: ' + format_count(total + 2, 'ملف'),
        'البحث 03: ' + format_count(total + 3, 'بطاقة'),
        'الحالة 04: ' + format_count(total + 4, 'سطر'),
        'الحفظ 05: ' + format_count(total + 5, 'بطاقة'),
        'المزيد 06: ' + format_count(total + 6, 'مهمة'),
        'التراجع 07: ' + format_count(total + 7, 'سطر'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_022(entries=None):
    """تقرير حتمي 022 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'تنبيه'),
        'الفرز 01: ' + format_count(total + 1, 'تنبيه'),
        'المسح 02: ' + format_count(total + 2, 'رسالة'),
        'التحديث 03: ' + format_count(total + 3, 'رسالة'),
        'التصفية 04: ' + format_count(total + 4, 'سطر'),
        'التفاصيل 05: ' + format_count(total + 5, 'ملف'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'سطر'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'مهمة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_023(entries=None):
    """تقرير حتمي 023 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'ملف'),
        'الملخص 01: ' + format_count(total + 1, 'ملف'),
        'الطي 02: ' + format_count(total + 2, 'تنبيه'),
        'أقل 03: ' + format_count(total + 3, 'ملف'),
        'المسح 04: ' + format_count(total + 4, 'رسالة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_024(entries=None):
    """تقرير حتمي 024 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'مهمة'),
        'المزيد 01: ' + format_count(total + 1, 'سطر'),
        'العرض 02: ' + format_count(total + 2, 'أمر'),
        'البحث 03: ' + format_count(total + 3, 'أمر'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_025(entries=None):
    """تقرير حتمي 025 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'تنبيه'),
        'المسح 01: ' + format_count(total + 1, 'بطاقة'),
        'التراجع 02: ' + format_count(total + 2, 'تنبيه'),
        'التصفية 03: ' + format_count(total + 3, 'سطر'),
        'التراجع 04: ' + format_count(total + 4, 'رسالة'),
        'الملخص 05: ' + format_count(total + 5, 'سطر'),
        'الترتيب 06: ' + format_count(total + 6, 'سطر'),
        'العرض 07: ' + format_count(total + 7, 'رسالة'),
        'الملخص 08: ' + format_count(total + 8, 'تنبيه'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_026(entries=None):
    """تقرير حتمي 026 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'دقيقة'),
        'التفاصيل 01: ' + format_count(total + 1, 'بطاقة'),
        'التراجع 02: ' + format_count(total + 2, 'دقيقة'),
        'التوسيع 03: ' + format_count(total + 3, 'دقيقة'),
        'التأكيد 04: ' + format_count(total + 4, 'رسالة'),
        'المسح 05: ' + format_count(total + 5, 'سطر'),
        'الإجراء 06: ' + format_count(total + 6, 'سطر'),
        'التفاصيل 07: ' + format_count(total + 7, 'رسالة'),
        'المزيد 08: ' + format_count(total + 8, 'مهمة'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_webhooks_027(entries=None):
    """تقرير حتمي 027 لمساحة التكاملات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'سطر'),
        'الطي 01: ' + format_count(total + 1, 'ملف'),
        'التفاصيل 02: ' + format_count(total + 2, 'سطر'),
        'التحديث 03: ' + format_count(total + 3, 'بطاقة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'IntegrationsWebhooks00Card', 'IntegrationsWebhooks01Card', 'IntegrationsWebhooks02Card', '_report_webhooks_001', '_report_webhooks_002', '_report_webhooks_003', '_report_webhooks_004', '_report_webhooks_005', '_report_webhooks_006', '_report_webhooks_007', '_report_webhooks_008', '_report_webhooks_009', '_report_webhooks_010', '_report_webhooks_011', '_report_webhooks_012', '_report_webhooks_013', '_report_webhooks_014', '_report_webhooks_015', '_report_webhooks_016', '_report_webhooks_017', '_report_webhooks_018', '_report_webhooks_019', '_report_webhooks_020', '_report_webhooks_021', '_report_webhooks_022', '_report_webhooks_023', '_report_webhooks_024', '_report_webhooks_025', '_report_webhooks_026', '_report_webhooks_027']
