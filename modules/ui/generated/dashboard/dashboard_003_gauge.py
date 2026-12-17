# -*- coding: utf-8 -*-
"""مكونات واجهة لوحة التحكم — حزمة gauge رقم 03.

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
DEFAULTS = {'الحفظ': 23, 'الحالة': 55, 'التفاصيل': 18, 'الاسترجاع': 23, 'الملخص': 68, 'العرض': 5}
LABELS = {'action': 'الحالة', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'دقيقة'}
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


class DashboardGauge00Card(QFrame):
    """بطاقة لوحة التحكم — gauge، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='لوحة التحكم · gauge 03 · المسح'):
        super().__init__(parent)
        self.setObjectName('luna_gen_dashboard_gauge_03_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'gauge'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_dashboard_gauge_03_00_header')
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


class DashboardGauge01Card(QFrame):
    """بطاقة لوحة التحكم — gauge، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='لوحة التحكم · gauge 03 · المسح'):
        super().__init__(parent)
        self.setObjectName('luna_gen_dashboard_gauge_03_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'gauge'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_dashboard_gauge_03_01_header')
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


class DashboardGauge02Card(QFrame):
    """بطاقة لوحة التحكم — gauge، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='لوحة التحكم · gauge 03 · البحث'):
        super().__init__(parent)
        self.setObjectName('luna_gen_dashboard_gauge_03_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'gauge'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_dashboard_gauge_03_02_header')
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



def _report_gauge_001(entries=None):
    """تقرير حتمي 001 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'ملف'),
        'التأكيد 01: ' + format_count(total + 1, 'بطاقة'),
        'الحالة 02: ' + format_count(total + 2, 'بطاقة'),
        'المزيد 03: ' + format_count(total + 3, 'تنبيه'),
        'التفاصيل 04: ' + format_count(total + 4, 'سطر'),
        'الملخص 05: ' + format_count(total + 5, 'تنبيه'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'بطاقة'),
        'الإخفاء 07: ' + format_count(total + 7, 'رسالة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_002(entries=None):
    """تقرير حتمي 002 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'سطر'),
        'التصفية 01: ' + format_count(total + 1, 'مهمة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'رسالة'),
        'الحفظ 03: ' + format_count(total + 3, 'رسالة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_003(entries=None):
    """تقرير حتمي 003 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'أمر'),
        'التفاصيل 01: ' + format_count(total + 1, 'بطاقة'),
        'البحث 02: ' + format_count(total + 2, 'مهمة'),
        'التوسيع 03: ' + format_count(total + 3, 'تنبيه'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'بطاقة'),
        'الترتيب 05: ' + format_count(total + 5, 'تنبيه'),
        'الترتيب 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_004(entries=None):
    """تقرير حتمي 004 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'رسالة'),
        'الفرز 01: ' + format_count(total + 1, 'تنبيه'),
        'التفاصيل 02: ' + format_count(total + 2, 'تنبيه'),
        'البحث 03: ' + format_count(total + 3, 'بطاقة'),
        'الترتيب 04: ' + format_count(total + 4, 'مهمة'),
        'الاسترجاع 05: ' + format_count(total + 5, 'أمر'),
        'أقل 06: ' + format_count(total + 6, 'بطاقة'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_005(entries=None):
    """تقرير حتمي 005 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'رسالة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'رسالة'),
        'الفرز 02: ' + format_count(total + 2, 'أمر'),
        'التفاصيل 03: ' + format_count(total + 3, 'دقيقة'),
        'الحالة 04: ' + format_count(total + 4, 'سطر'),
        'الحالة 05: ' + format_count(total + 5, 'سطر'),
        'التأكيد 06: ' + format_count(total + 6, 'دقيقة'),
        'التفاصيل 07: ' + format_count(total + 7, 'دقيقة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_006(entries=None):
    """تقرير حتمي 006 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'تنبيه'),
        'التفاصيل 01: ' + format_count(total + 1, 'ملف'),
        'التأكيد 02: ' + format_count(total + 2, 'أمر'),
        'التحديث 03: ' + format_count(total + 3, 'بطاقة'),
        'الإخفاء 04: ' + format_count(total + 4, 'بطاقة'),
        'الحفظ 05: ' + format_count(total + 5, 'رسالة'),
        'التفاصيل 06: ' + format_count(total + 6, 'بطاقة'),
        'الفرز 07: ' + format_count(total + 7, 'بطاقة'),
        'الحالة 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_007(entries=None):
    """تقرير حتمي 007 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'رسالة'),
        'المسح 01: ' + format_count(total + 1, 'بطاقة'),
        'التصفية 02: ' + format_count(total + 2, 'بطاقة'),
        'الإخفاء 03: ' + format_count(total + 3, 'تنبيه'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_008(entries=None):
    """تقرير حتمي 008 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'دقيقة'),
        'أقل 01: ' + format_count(total + 1, 'دقيقة'),
        'البحث 02: ' + format_count(total + 2, 'رسالة'),
        'التراجع 03: ' + format_count(total + 3, 'سطر'),
        'التوسيع 04: ' + format_count(total + 4, 'ملف'),
        'الملخص 05: ' + format_count(total + 5, 'مهمة'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'أمر'),
        'الترتيب 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_009(entries=None):
    """تقرير حتمي 009 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'رسالة'),
        'التأكيد 01: ' + format_count(total + 1, 'دقيقة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'دقيقة'),
        'التأكيد 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_010(entries=None):
    """تقرير حتمي 010 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'سطر'),
        'الفرز 01: ' + format_count(total + 1, 'تنبيه'),
        'الحفظ 02: ' + format_count(total + 2, 'سطر'),
        'الملخص 03: ' + format_count(total + 3, 'دقيقة'),
        'المسح 04: ' + format_count(total + 4, 'سطر'),
        'التحديث 05: ' + format_count(total + 5, 'تنبيه'),
        'التفاصيل 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_011(entries=None):
    """تقرير حتمي 011 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'تنبيه'),
        'البحث 01: ' + format_count(total + 1, 'مهمة'),
        'البحث 02: ' + format_count(total + 2, 'مهمة'),
        'فشل 03: ' + format_count(total + 3, 'مهمة'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'رسالة'),
        'الطي 05: ' + format_count(total + 5, 'تنبيه'),
        'التفاصيل 06: ' + format_count(total + 6, 'تنبيه'),
        'الاسترجاع 07: ' + format_count(total + 7, 'سطر'),
        'الترتيب 08: ' + format_count(total + 8, 'تنبيه'),
        'التأكيد 09: ' + format_count(total + 9, 'ملف'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_012(entries=None):
    """تقرير حتمي 012 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'دقيقة'),
        'التصفية 01: ' + format_count(total + 1, 'مهمة'),
        'الإجراء 02: ' + format_count(total + 2, 'سطر'),
        'فشل 03: ' + format_count(total + 3, 'بطاقة'),
        'فشل 04: ' + format_count(total + 4, 'بطاقة'),
        'التصفية 05: ' + format_count(total + 5, 'دقيقة'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'أمر'),
        'أقل 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_013(entries=None):
    """تقرير حتمي 013 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'سطر'),
        'الفرز 01: ' + format_count(total + 1, 'تنبيه'),
        'تم 02: ' + format_count(total + 2, 'أمر'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'رسالة'),
        'المزيد 04: ' + format_count(total + 4, 'سطر'),
        'التوسيع 05: ' + format_count(total + 5, 'سطر'),
        'التفاصيل 06: ' + format_count(total + 6, 'أمر'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'تنبيه'),
        'التأكيد 08: ' + format_count(total + 8, 'مهمة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_014(entries=None):
    """تقرير حتمي 014 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'بطاقة'),
        'الطي 01: ' + format_count(total + 1, 'دقيقة'),
        'التأكيد 02: ' + format_count(total + 2, 'تنبيه'),
        'تم 03: ' + format_count(total + 3, 'مهمة'),
        'فشل 04: ' + format_count(total + 4, 'أمر'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'ملف'),
        'الملخص 06: ' + format_count(total + 6, 'سطر'),
        'البحث 07: ' + format_count(total + 7, 'مهمة'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_015(entries=None):
    """تقرير حتمي 015 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'سطر'),
        'أقل 01: ' + format_count(total + 1, 'دقيقة'),
        'تم 02: ' + format_count(total + 2, 'تنبيه'),
        'الحفظ 03: ' + format_count(total + 3, 'أمر'),
        'المسح 04: ' + format_count(total + 4, 'بطاقة'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'ملف'),
        'التصفية 06: ' + format_count(total + 6, 'سطر'),
        'الطي 07: ' + format_count(total + 7, 'أمر'),
        'الإخفاء 08: ' + format_count(total + 8, 'دقيقة'),
        'التصفية 09: ' + format_count(total + 9, 'أمر'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_016(entries=None):
    """تقرير حتمي 016 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'أمر'),
        'تم 01: ' + format_count(total + 1, 'بطاقة'),
        'فشل 02: ' + format_count(total + 2, 'دقيقة'),
        'الإخفاء 03: ' + format_count(total + 3, 'بطاقة'),
        'الفرز 04: ' + format_count(total + 4, 'ملف'),
        'تم 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_017(entries=None):
    """تقرير حتمي 017 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'بطاقة'),
        'الترتيب 01: ' + format_count(total + 1, 'تنبيه'),
        'التصفية 02: ' + format_count(total + 2, 'مهمة'),
        'الاسترجاع 03: ' + format_count(total + 3, 'تنبيه'),
        'التصفية 04: ' + format_count(total + 4, 'بطاقة'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'بطاقة'),
        'الطي 06: ' + format_count(total + 6, 'دقيقة'),
        'الاسترجاع 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_018(entries=None):
    """تقرير حتمي 018 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'تنبيه'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'ملف'),
        'الطي 02: ' + format_count(total + 2, 'سطر'),
        'الإجراء 03: ' + format_count(total + 3, 'ملف'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_019(entries=None):
    """تقرير حتمي 019 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'ملف'),
        'التراجع 01: ' + format_count(total + 1, 'رسالة'),
        'الإخفاء 02: ' + format_count(total + 2, 'تنبيه'),
        'التفاصيل 03: ' + format_count(total + 3, 'تنبيه'),
        'التصفية 04: ' + format_count(total + 4, 'رسالة'),
        'فشل 05: ' + format_count(total + 5, 'ملف'),
        'الطي 06: ' + format_count(total + 6, 'أمر'),
        'المسح 07: ' + format_count(total + 7, 'أمر'),
        'الإخفاء 08: ' + format_count(total + 8, 'بطاقة'),
        'المسح 09: ' + format_count(total + 9, 'مهمة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_020(entries=None):
    """تقرير حتمي 020 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'ملف'),
        'الإخفاء 01: ' + format_count(total + 1, 'رسالة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'دقيقة'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'رسالة'),
        'الاسترجاع 04: ' + format_count(total + 4, 'دقيقة'),
        'الطي 05: ' + format_count(total + 5, 'سطر'),
        'التصفية 06: ' + format_count(total + 6, 'دقيقة'),
        'تم 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_021(entries=None):
    """تقرير حتمي 021 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'دقيقة'),
        'أقل 01: ' + format_count(total + 1, 'رسالة'),
        'الطي 02: ' + format_count(total + 2, 'دقيقة'),
        'الحفظ 03: ' + format_count(total + 3, 'رسالة'),
        'التراجع 04: ' + format_count(total + 4, 'أمر'),
        'التفاصيل 05: ' + format_count(total + 5, 'تنبيه'),
        'المسح 06: ' + format_count(total + 6, 'رسالة'),
        'الفرز 07: ' + format_count(total + 7, 'مهمة'),
        'التراجع 08: ' + format_count(total + 8, 'مهمة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_022(entries=None):
    """تقرير حتمي 022 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'بطاقة'),
        'المزيد 01: ' + format_count(total + 1, 'مهمة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'رسالة'),
        'أقل 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_023(entries=None):
    """تقرير حتمي 023 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'ملف'),
        'الطي 01: ' + format_count(total + 1, 'تنبيه'),
        'التحديث 02: ' + format_count(total + 2, 'بطاقة'),
        'الاسترجاع 03: ' + format_count(total + 3, 'تنبيه'),
        'التأكيد 04: ' + format_count(total + 4, 'أمر'),
        'فشل 05: ' + format_count(total + 5, 'سطر'),
        'المسح 06: ' + format_count(total + 6, 'ملف'),
        'التفاصيل 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_024(entries=None):
    """تقرير حتمي 024 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'دقيقة'),
        'الترتيب 01: ' + format_count(total + 1, 'أمر'),
        'التوسيع 02: ' + format_count(total + 2, 'أمر'),
        'العرض 03: ' + format_count(total + 3, 'دقيقة'),
        'الإخفاء 04: ' + format_count(total + 4, 'مهمة'),
        'التحديث 05: ' + format_count(total + 5, 'تنبيه'),
        'الملخص 06: ' + format_count(total + 6, 'بطاقة'),
        'الحفظ 07: ' + format_count(total + 7, 'تنبيه'),
        'الحالة 08: ' + format_count(total + 8, 'ملف'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_025(entries=None):
    """تقرير حتمي 025 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'ملف'),
        'الطي 01: ' + format_count(total + 1, 'ملف'),
        'التوسيع 02: ' + format_count(total + 2, 'بطاقة'),
        'التأكيد 03: ' + format_count(total + 3, 'بطاقة'),
        'العرض 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_026(entries=None):
    """تقرير حتمي 026 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'سطر'),
        'العرض 01: ' + format_count(total + 1, 'تنبيه'),
        'أقل 02: ' + format_count(total + 2, 'بطاقة'),
        'تم 03: ' + format_count(total + 3, 'أمر'),
        'الملخص 04: ' + format_count(total + 4, 'بطاقة'),
        'التصفية 05: ' + format_count(total + 5, 'تنبيه'),
        'الحالة 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_gauge_027(entries=None):
    """تقرير حتمي 027 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'مهمة'),
        'المسح 01: ' + format_count(total + 1, 'تنبيه'),
        'فشل 02: ' + format_count(total + 2, 'أمر'),
        'فشل 03: ' + format_count(total + 3, 'تنبيه'),
        'التراجع 04: ' + format_count(total + 4, 'ملف'),
        'المزيد 05: ' + format_count(total + 5, 'رسالة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'DashboardGauge00Card', 'DashboardGauge01Card', 'DashboardGauge02Card', '_report_gauge_001', '_report_gauge_002', '_report_gauge_003', '_report_gauge_004', '_report_gauge_005', '_report_gauge_006', '_report_gauge_007', '_report_gauge_008', '_report_gauge_009', '_report_gauge_010', '_report_gauge_011', '_report_gauge_012', '_report_gauge_013', '_report_gauge_014', '_report_gauge_015', '_report_gauge_016', '_report_gauge_017', '_report_gauge_018', '_report_gauge_019', '_report_gauge_020', '_report_gauge_021', '_report_gauge_022', '_report_gauge_023', '_report_gauge_024', '_report_gauge_025', '_report_gauge_026', '_report_gauge_027']
