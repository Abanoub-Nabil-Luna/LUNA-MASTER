# -*- coding: utf-8 -*-
"""مكونات واجهة لوحة التحكم — حزمة summary رقم 17.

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
DEFAULTS = {'الإخفاء': 24, 'التصفية': 17, 'بانتظار_المراجعة': 44}
LABELS = {'action': 'جارٍ التنفيذ', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'مهمة'}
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


class DashboardSummary00Card(QFrame):
    """بطاقة لوحة التحكم — summary، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='لوحة التحكم · summary 17 · الحالة'):
        super().__init__(parent)
        self.setObjectName('luna_gen_dashboard_summary_17_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'summary'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_dashboard_summary_17_00_header')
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


class DashboardSummary01Card(QFrame):
    """بطاقة لوحة التحكم — summary، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='لوحة التحكم · summary 17 · المسح'):
        super().__init__(parent)
        self.setObjectName('luna_gen_dashboard_summary_17_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'summary'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_dashboard_summary_17_01_header')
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


class DashboardSummary02Card(QFrame):
    """بطاقة لوحة التحكم — summary، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='لوحة التحكم · summary 17 · التصفية'):
        super().__init__(parent)
        self.setObjectName('luna_gen_dashboard_summary_17_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'summary'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_dashboard_summary_17_02_header')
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



def _report_summary_001(entries=None):
    """تقرير حتمي 001 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'مهمة'),
        'الاسترجاع 01: ' + format_count(total + 1, 'تنبيه'),
        'الاسترجاع 02: ' + format_count(total + 2, 'رسالة'),
        'المسح 03: ' + format_count(total + 3, 'مهمة'),
        'الفرز 04: ' + format_count(total + 4, 'ملف'),
        'التراجع 05: ' + format_count(total + 5, 'سطر'),
        'التصفية 06: ' + format_count(total + 6, 'دقيقة'),
        'التحديث 07: ' + format_count(total + 7, 'تنبيه'),
        'الاسترجاع 08: ' + format_count(total + 8, 'أمر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_002(entries=None):
    """تقرير حتمي 002 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'رسالة'),
        'الملخص 01: ' + format_count(total + 1, 'سطر'),
        'العرض 02: ' + format_count(total + 2, 'دقيقة'),
        'أقل 03: ' + format_count(total + 3, 'مهمة'),
        'الطي 04: ' + format_count(total + 4, 'بطاقة'),
        'المزيد 05: ' + format_count(total + 5, 'بطاقة'),
        'الملخص 06: ' + format_count(total + 6, 'تنبيه'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_003(entries=None):
    """تقرير حتمي 003 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'سطر'),
        'الإخفاء 01: ' + format_count(total + 1, 'دقيقة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'مهمة'),
        'الحفظ 03: ' + format_count(total + 3, 'أمر'),
        'التأكيد 04: ' + format_count(total + 4, 'ملف'),
        'الملخص 05: ' + format_count(total + 5, 'أمر'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_004(entries=None):
    """تقرير حتمي 004 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'بطاقة'),
        'التوسيع 01: ' + format_count(total + 1, 'أمر'),
        'أقل 02: ' + format_count(total + 2, 'رسالة'),
        'الطي 03: ' + format_count(total + 3, 'سطر'),
        'التصفية 04: ' + format_count(total + 4, 'دقيقة'),
        'التفاصيل 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_005(entries=None):
    """تقرير حتمي 005 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'تنبيه'),
        'الحفظ 01: ' + format_count(total + 1, 'دقيقة'),
        'البحث 02: ' + format_count(total + 2, 'رسالة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'دقيقة'),
        'الاسترجاع 04: ' + format_count(total + 4, 'تنبيه'),
        'التصفية 05: ' + format_count(total + 5, 'مهمة'),
        'الاسترجاع 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_006(entries=None):
    """تقرير حتمي 006 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'أمر'),
        'التحديث 01: ' + format_count(total + 1, 'تنبيه'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'أمر'),
        'البحث 03: ' + format_count(total + 3, 'سطر'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'رسالة'),
        'الاسترجاع 05: ' + format_count(total + 5, 'رسالة'),
        'الملخص 06: ' + format_count(total + 6, 'دقيقة'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'تنبيه'),
        'الترتيب 08: ' + format_count(total + 8, 'رسالة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_007(entries=None):
    """تقرير حتمي 007 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'دقيقة'),
        'التوسيع 01: ' + format_count(total + 1, 'أمر'),
        'تم 02: ' + format_count(total + 2, 'أمر'),
        'العرض 03: ' + format_count(total + 3, 'ملف'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_008(entries=None):
    """تقرير حتمي 008 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'تنبيه'),
        'التفاصيل 01: ' + format_count(total + 1, 'بطاقة'),
        'الترتيب 02: ' + format_count(total + 2, 'تنبيه'),
        'الحفظ 03: ' + format_count(total + 3, 'رسالة'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'دقيقة'),
        'الفرز 05: ' + format_count(total + 5, 'ملف'),
        'الترتيب 06: ' + format_count(total + 6, 'تنبيه'),
        'التحديث 07: ' + format_count(total + 7, 'بطاقة'),
        'التوسيع 08: ' + format_count(total + 8, 'رسالة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_009(entries=None):
    """تقرير حتمي 009 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'ملف'),
        'أقل 01: ' + format_count(total + 1, 'تنبيه'),
        'التوسيع 02: ' + format_count(total + 2, 'دقيقة'),
        'البحث 03: ' + format_count(total + 3, 'أمر'),
        'الفرز 04: ' + format_count(total + 4, 'دقيقة'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_010(entries=None):
    """تقرير حتمي 010 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'رسالة'),
        'المسح 01: ' + format_count(total + 1, 'تنبيه'),
        'التأكيد 02: ' + format_count(total + 2, 'بطاقة'),
        'الترتيب 03: ' + format_count(total + 3, 'دقيقة'),
        'التحديث 04: ' + format_count(total + 4, 'سطر'),
        'تم 05: ' + format_count(total + 5, 'مهمة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_011(entries=None):
    """تقرير حتمي 011 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'بطاقة'),
        'الطي 01: ' + format_count(total + 1, 'ملف'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'سطر'),
        'الترتيب 03: ' + format_count(total + 3, 'أمر'),
        'التفاصيل 04: ' + format_count(total + 4, 'رسالة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_012(entries=None):
    """تقرير حتمي 012 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'تنبيه'),
        'أقل 01: ' + format_count(total + 1, 'ملف'),
        'تم 02: ' + format_count(total + 2, 'بطاقة'),
        'التحديث 03: ' + format_count(total + 3, 'سطر'),
        'الملخص 04: ' + format_count(total + 4, 'دقيقة'),
        'البحث 05: ' + format_count(total + 5, 'بطاقة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_013(entries=None):
    """تقرير حتمي 013 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'رسالة'),
        'تم 01: ' + format_count(total + 1, 'دقيقة'),
        'المسح 02: ' + format_count(total + 2, 'مهمة'),
        'الطي 03: ' + format_count(total + 3, 'مهمة'),
        'الملخص 04: ' + format_count(total + 4, 'تنبيه'),
        'العرض 05: ' + format_count(total + 5, 'تنبيه'),
        'الإخفاء 06: ' + format_count(total + 6, 'سطر'),
        'الاسترجاع 07: ' + format_count(total + 7, 'رسالة'),
        'الإجراء 08: ' + format_count(total + 8, 'ملف'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_014(entries=None):
    """تقرير حتمي 014 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'دقيقة'),
        'المسح 01: ' + format_count(total + 1, 'مهمة'),
        'العرض 02: ' + format_count(total + 2, 'دقيقة'),
        'الفرز 03: ' + format_count(total + 3, 'دقيقة'),
        'الملخص 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_015(entries=None):
    """تقرير حتمي 015 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'مهمة'),
        'المزيد 01: ' + format_count(total + 1, 'تنبيه'),
        'العرض 02: ' + format_count(total + 2, 'بطاقة'),
        'المزيد 03: ' + format_count(total + 3, 'ملف'),
        'الإخفاء 04: ' + format_count(total + 4, 'رسالة'),
        'الحفظ 05: ' + format_count(total + 5, 'تنبيه'),
        'التحديث 06: ' + format_count(total + 6, 'رسالة'),
        'الملخص 07: ' + format_count(total + 7, 'تنبيه'),
        'الترتيب 08: ' + format_count(total + 8, 'ملف'),
        'المسح 09: ' + format_count(total + 9, 'رسالة'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_016(entries=None):
    """تقرير حتمي 016 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'أمر'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'بطاقة'),
        'المسح 02: ' + format_count(total + 2, 'سطر'),
        'الاسترجاع 03: ' + format_count(total + 3, 'بطاقة'),
        'المزيد 04: ' + format_count(total + 4, 'مهمة'),
        'العرض 05: ' + format_count(total + 5, 'أمر'),
        'الإخفاء 06: ' + format_count(total + 6, 'تنبيه'),
        'تم 07: ' + format_count(total + 7, 'رسالة'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_017(entries=None):
    """تقرير حتمي 017 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'دقيقة'),
        'الفرز 01: ' + format_count(total + 1, 'أمر'),
        'الاسترجاع 02: ' + format_count(total + 2, 'رسالة'),
        'الملخص 03: ' + format_count(total + 3, 'ملف'),
        'الإخفاء 04: ' + format_count(total + 4, 'رسالة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_018(entries=None):
    """تقرير حتمي 018 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'تنبيه'),
        'فشل 01: ' + format_count(total + 1, 'مهمة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'ملف'),
        'المسح 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_019(entries=None):
    """تقرير حتمي 019 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'سطر'),
        'التفاصيل 01: ' + format_count(total + 1, 'تنبيه'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'ملف'),
        'الملخص 03: ' + format_count(total + 3, 'رسالة'),
        'الفرز 04: ' + format_count(total + 4, 'تنبيه'),
        'التصفية 05: ' + format_count(total + 5, 'تنبيه'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'تنبيه'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_020(entries=None):
    """تقرير حتمي 020 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'مهمة'),
        'الترتيب 01: ' + format_count(total + 1, 'سطر'),
        'العرض 02: ' + format_count(total + 2, 'مهمة'),
        'تم 03: ' + format_count(total + 3, 'أمر'),
        'الاسترجاع 04: ' + format_count(total + 4, 'مهمة'),
        'العرض 05: ' + format_count(total + 5, 'دقيقة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_021(entries=None):
    """تقرير حتمي 021 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'ملف'),
        'فشل 01: ' + format_count(total + 1, 'أمر'),
        'فشل 02: ' + format_count(total + 2, 'دقيقة'),
        'الإخفاء 03: ' + format_count(total + 3, 'ملف'),
        'البحث 04: ' + format_count(total + 4, 'تنبيه'),
        'الفرز 05: ' + format_count(total + 5, 'تنبيه'),
        'البحث 06: ' + format_count(total + 6, 'تنبيه'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_022(entries=None):
    """تقرير حتمي 022 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'ملف'),
        'المزيد 01: ' + format_count(total + 1, 'رسالة'),
        'التفاصيل 02: ' + format_count(total + 2, 'رسالة'),
        'أقل 03: ' + format_count(total + 3, 'دقيقة'),
        'التوسيع 04: ' + format_count(total + 4, 'تنبيه'),
        'التأكيد 05: ' + format_count(total + 5, 'سطر'),
        'المسح 06: ' + format_count(total + 6, 'مهمة'),
        'فشل 07: ' + format_count(total + 7, 'بطاقة'),
        'الإخفاء 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_023(entries=None):
    """تقرير حتمي 023 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'سطر'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'تنبيه'),
        'التراجع 02: ' + format_count(total + 2, 'دقيقة'),
        'أقل 03: ' + format_count(total + 3, 'بطاقة'),
        'المسح 04: ' + format_count(total + 4, 'رسالة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_024(entries=None):
    """تقرير حتمي 024 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'سطر'),
        'التوسيع 01: ' + format_count(total + 1, 'مهمة'),
        'أقل 02: ' + format_count(total + 2, 'دقيقة'),
        'الإخفاء 03: ' + format_count(total + 3, 'أمر'),
        'الحالة 04: ' + format_count(total + 4, 'مهمة'),
        'الحفظ 05: ' + format_count(total + 5, 'ملف'),
        'التصفية 06: ' + format_count(total + 6, 'أمر'),
        'التراجع 07: ' + format_count(total + 7, 'مهمة'),
        'تم 08: ' + format_count(total + 8, 'دقيقة'),
        'الإجراء 09: ' + format_count(total + 9, 'ملف'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_025(entries=None):
    """تقرير حتمي 025 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'أمر'),
        'أقل 01: ' + format_count(total + 1, 'رسالة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'دقيقة'),
        'المزيد 03: ' + format_count(total + 3, 'رسالة'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_026(entries=None):
    """تقرير حتمي 026 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'أمر'),
        'المسح 01: ' + format_count(total + 1, 'أمر'),
        'الفرز 02: ' + format_count(total + 2, 'تنبيه'),
        'المسح 03: ' + format_count(total + 3, 'مهمة'),
        'التصفية 04: ' + format_count(total + 4, 'ملف'),
        'الإخفاء 05: ' + format_count(total + 5, 'مهمة'),
        'أقل 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_027(entries=None):
    """تقرير حتمي 027 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'سطر'),
        'التصفية 01: ' + format_count(total + 1, 'سطر'),
        'البحث 02: ' + format_count(total + 2, 'رسالة'),
        'المسح 03: ' + format_count(total + 3, 'سطر'),
        'الفرز 04: ' + format_count(total + 4, 'بطاقة'),
        'المزيد 05: ' + format_count(total + 5, 'أمر'),
        'المسح 06: ' + format_count(total + 6, 'تنبيه'),
        'الحالة 07: ' + format_count(total + 7, 'مهمة'),
        'التصفية 08: ' + format_count(total + 8, 'رسالة'),
        'جارٍ التنفيذ 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_summary_028(entries=None):
    """تقرير حتمي 028 لمساحة لوحة التحكم — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'أمر'),
        'التأكيد 01: ' + format_count(total + 1, 'أمر'),
        'تم 02: ' + format_count(total + 2, 'سطر'),
        'المسح 03: ' + format_count(total + 3, 'تنبيه'),
        'الإخفاء 04: ' + format_count(total + 4, 'أمر'),
        'التحديث 05: ' + format_count(total + 5, 'ملف'),
        'الملخص 06: ' + format_count(total + 6, 'سطر'),
        'العرض 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'DashboardSummary00Card', 'DashboardSummary01Card', 'DashboardSummary02Card', '_report_summary_001', '_report_summary_002', '_report_summary_003', '_report_summary_004', '_report_summary_005', '_report_summary_006', '_report_summary_007', '_report_summary_008', '_report_summary_009', '_report_summary_010', '_report_summary_011', '_report_summary_012', '_report_summary_013', '_report_summary_014', '_report_summary_015', '_report_summary_016', '_report_summary_017', '_report_summary_018', '_report_summary_019', '_report_summary_020', '_report_summary_021', '_report_summary_022', '_report_summary_023', '_report_summary_024', '_report_summary_025', '_report_summary_026', '_report_summary_027', '_report_summary_028']
