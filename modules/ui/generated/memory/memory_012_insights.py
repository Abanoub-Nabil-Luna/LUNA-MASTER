# -*- coding: utf-8 -*-
"""مكونات واجهة الذاكرة — حزمة insights رقم 12.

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
DEFAULTS = {'الملخص': 91, 'البحث': 52, 'فشل': 55}
LABELS = {'action': 'التحديث', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'ملف'}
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


class MemoryInsights00Card(QFrame):
    """بطاقة الذاكرة — insights، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الذاكرة · insights 12 · الإخفاء'):
        super().__init__(parent)
        self.setObjectName('luna_gen_memory_insights_12_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'insights'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_memory_insights_12_00_header')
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


class MemoryInsights01Card(QFrame):
    """بطاقة الذاكرة — insights، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الذاكرة · insights 12 · الترتيب'):
        super().__init__(parent)
        self.setObjectName('luna_gen_memory_insights_12_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'insights'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_memory_insights_12_01_header')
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


class MemoryInsights02Card(QFrame):
    """بطاقة الذاكرة — insights، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الذاكرة · insights 12 · الحالة'):
        super().__init__(parent)
        self.setObjectName('luna_gen_memory_insights_12_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'insights'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_memory_insights_12_02_header')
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



def _report_insights_001(entries=None):
    """تقرير حتمي 001 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'مهمة'),
        'الطي 01: ' + format_count(total + 1, 'تنبيه'),
        'التأكيد 02: ' + format_count(total + 2, 'تنبيه'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'ملف'),
        'المسح 04: ' + format_count(total + 4, 'دقيقة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_002(entries=None):
    """تقرير حتمي 002 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'سطر'),
        'أقل 01: ' + format_count(total + 1, 'أمر'),
        'الإخفاء 02: ' + format_count(total + 2, 'أمر'),
        'البحث 03: ' + format_count(total + 3, 'بطاقة'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'مهمة'),
        'الحالة 05: ' + format_count(total + 5, 'أمر'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'أمر'),
        'الإخفاء 07: ' + format_count(total + 7, 'رسالة'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_003(entries=None):
    """تقرير حتمي 003 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'ملف'),
        'العرض 01: ' + format_count(total + 1, 'أمر'),
        'الاسترجاع 02: ' + format_count(total + 2, 'دقيقة'),
        'الاسترجاع 03: ' + format_count(total + 3, 'أمر'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_004(entries=None):
    """تقرير حتمي 004 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'سطر'),
        'الترتيب 01: ' + format_count(total + 1, 'ملف'),
        'الملخص 02: ' + format_count(total + 2, 'دقيقة'),
        'العرض 03: ' + format_count(total + 3, 'دقيقة'),
        'الحفظ 04: ' + format_count(total + 4, 'ملف'),
        'الفرز 05: ' + format_count(total + 5, 'دقيقة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_005(entries=None):
    """تقرير حتمي 005 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'دقيقة'),
        'الحفظ 01: ' + format_count(total + 1, 'رسالة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'أمر'),
        'العرض 03: ' + format_count(total + 3, 'أمر'),
        'العرض 04: ' + format_count(total + 4, 'مهمة'),
        'تم 05: ' + format_count(total + 5, 'رسالة'),
        'الإخفاء 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_006(entries=None):
    """تقرير حتمي 006 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'أمر'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'مهمة'),
        'الملخص 02: ' + format_count(total + 2, 'دقيقة'),
        'المسح 03: ' + format_count(total + 3, 'بطاقة'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_007(entries=None):
    """تقرير حتمي 007 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'ملف'),
        'الترتيب 01: ' + format_count(total + 1, 'أمر'),
        'التأكيد 02: ' + format_count(total + 2, 'دقيقة'),
        'الإخفاء 03: ' + format_count(total + 3, 'رسالة'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_008(entries=None):
    """تقرير حتمي 008 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'تنبيه'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'مهمة'),
        'العرض 02: ' + format_count(total + 2, 'تنبيه'),
        'التوسيع 03: ' + format_count(total + 3, 'رسالة'),
        'الحفظ 04: ' + format_count(total + 4, 'رسالة'),
        'التأكيد 05: ' + format_count(total + 5, 'أمر'),
        'الترتيب 06: ' + format_count(total + 6, 'سطر'),
        'الاسترجاع 07: ' + format_count(total + 7, 'دقيقة'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_009(entries=None):
    """تقرير حتمي 009 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'ملف'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'ملف'),
        'التصفية 02: ' + format_count(total + 2, 'أمر'),
        'الحالة 03: ' + format_count(total + 3, 'بطاقة'),
        'التأكيد 04: ' + format_count(total + 4, 'ملف'),
        'أقل 05: ' + format_count(total + 5, 'ملف'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'بطاقة'),
        'تم 07: ' + format_count(total + 7, 'ملف'),
        'جارٍ التنفيذ 08: ' + format_count(total + 8, 'ملف'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_010(entries=None):
    """تقرير حتمي 010 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'مهمة'),
        'التوسيع 01: ' + format_count(total + 1, 'بطاقة'),
        'الحفظ 02: ' + format_count(total + 2, 'سطر'),
        'الاسترجاع 03: ' + format_count(total + 3, 'بطاقة'),
        'المزيد 04: ' + format_count(total + 4, 'سطر'),
        'المسح 05: ' + format_count(total + 5, 'بطاقة'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'تنبيه'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_011(entries=None):
    """تقرير حتمي 011 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'دقيقة'),
        'البحث 01: ' + format_count(total + 1, 'مهمة'),
        'تم 02: ' + format_count(total + 2, 'مهمة'),
        'تم 03: ' + format_count(total + 3, 'رسالة'),
        'التراجع 04: ' + format_count(total + 4, 'سطر'),
        'التراجع 05: ' + format_count(total + 5, 'ملف'),
        'التراجع 06: ' + format_count(total + 6, 'بطاقة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_012(entries=None):
    """تقرير حتمي 012 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'ملف'),
        'الإخفاء 01: ' + format_count(total + 1, 'ملف'),
        'العرض 02: ' + format_count(total + 2, 'سطر'),
        'التفاصيل 03: ' + format_count(total + 3, 'رسالة'),
        'التحديث 04: ' + format_count(total + 4, 'مهمة'),
        'الحالة 05: ' + format_count(total + 5, 'بطاقة'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'تنبيه'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_013(entries=None):
    """تقرير حتمي 013 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'ملف'),
        'الترتيب 01: ' + format_count(total + 1, 'سطر'),
        'المسح 02: ' + format_count(total + 2, 'تنبيه'),
        'أقل 03: ' + format_count(total + 3, 'رسالة'),
        'العرض 04: ' + format_count(total + 4, 'سطر'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_014(entries=None):
    """تقرير حتمي 014 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'بطاقة'),
        'التصفية 01: ' + format_count(total + 1, 'ملف'),
        'العرض 02: ' + format_count(total + 2, 'رسالة'),
        'الملخص 03: ' + format_count(total + 3, 'بطاقة'),
        'أقل 04: ' + format_count(total + 4, 'ملف'),
        'التصفية 05: ' + format_count(total + 5, 'مهمة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_015(entries=None):
    """تقرير حتمي 015 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'بطاقة'),
        'الملخص 01: ' + format_count(total + 1, 'تنبيه'),
        'المسح 02: ' + format_count(total + 2, 'سطر'),
        'تم 03: ' + format_count(total + 3, 'بطاقة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_016(entries=None):
    """تقرير حتمي 016 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'ملف'),
        'فشل 01: ' + format_count(total + 1, 'سطر'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'تنبيه'),
        'الإخفاء 03: ' + format_count(total + 3, 'رسالة'),
        'التصفية 04: ' + format_count(total + 4, 'ملف'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_017(entries=None):
    """تقرير حتمي 017 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'مهمة'),
        'الإجراء 01: ' + format_count(total + 1, 'ملف'),
        'الحالة 02: ' + format_count(total + 2, 'بطاقة'),
        'الحالة 03: ' + format_count(total + 3, 'سطر'),
        'التأكيد 04: ' + format_count(total + 4, 'أمر'),
        'التفاصيل 05: ' + format_count(total + 5, 'دقيقة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_018(entries=None):
    """تقرير حتمي 018 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'بطاقة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'سطر'),
        'التصفية 02: ' + format_count(total + 2, 'رسالة'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'سطر'),
        'الاسترجاع 04: ' + format_count(total + 4, 'مهمة'),
        'تم 05: ' + format_count(total + 5, 'رسالة'),
        'الحالة 06: ' + format_count(total + 6, 'تنبيه'),
        'الحفظ 07: ' + format_count(total + 7, 'رسالة'),
        'فشل 08: ' + format_count(total + 8, 'أمر'),
        'العرض 09: ' + format_count(total + 9, 'أمر'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_019(entries=None):
    """تقرير حتمي 019 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'بطاقة'),
        'البحث 01: ' + format_count(total + 1, 'سطر'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'ملف'),
        'العرض 03: ' + format_count(total + 3, 'تنبيه'),
        'التأكيد 04: ' + format_count(total + 4, 'سطر'),
        'الفرز 05: ' + format_count(total + 5, 'سطر'),
        'الترتيب 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_020(entries=None):
    """تقرير حتمي 020 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'تنبيه'),
        'التأكيد 01: ' + format_count(total + 1, 'مهمة'),
        'الفرز 02: ' + format_count(total + 2, 'تنبيه'),
        'الترتيب 03: ' + format_count(total + 3, 'أمر'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'ملف'),
        'المزيد 05: ' + format_count(total + 5, 'بطاقة'),
        'الاسترجاع 06: ' + format_count(total + 6, 'دقيقة'),
        'التحديث 07: ' + format_count(total + 7, 'أمر'),
        'العرض 08: ' + format_count(total + 8, 'رسالة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_021(entries=None):
    """تقرير حتمي 021 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'بطاقة'),
        'أقل 01: ' + format_count(total + 1, 'رسالة'),
        'الحالة 02: ' + format_count(total + 2, 'دقيقة'),
        'الاسترجاع 03: ' + format_count(total + 3, 'ملف'),
        'الإجراء 04: ' + format_count(total + 4, 'بطاقة'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'ملف'),
        'الحالة 06: ' + format_count(total + 6, 'مهمة'),
        'التوسيع 07: ' + format_count(total + 7, 'أمر'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_022(entries=None):
    """تقرير حتمي 022 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'أمر'),
        'الحالة 01: ' + format_count(total + 1, 'دقيقة'),
        'التأكيد 02: ' + format_count(total + 2, 'أمر'),
        'التصفية 03: ' + format_count(total + 3, 'أمر'),
        'العرض 04: ' + format_count(total + 4, 'بطاقة'),
        'الاسترجاع 05: ' + format_count(total + 5, 'تنبيه'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_023(entries=None):
    """تقرير حتمي 023 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'أمر'),
        'العرض 01: ' + format_count(total + 1, 'تنبيه'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'سطر'),
        'الفرز 03: ' + format_count(total + 3, 'ملف'),
        'العرض 04: ' + format_count(total + 4, 'بطاقة'),
        'الترتيب 05: ' + format_count(total + 5, 'رسالة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_024(entries=None):
    """تقرير حتمي 024 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'مهمة'),
        'الترتيب 01: ' + format_count(total + 1, 'دقيقة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'دقيقة'),
        'أقل 03: ' + format_count(total + 3, 'دقيقة'),
        'الملخص 04: ' + format_count(total + 4, 'رسالة'),
        'العرض 05: ' + format_count(total + 5, 'دقيقة'),
        'التأكيد 06: ' + format_count(total + 6, 'أمر'),
        'التأكيد 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_025(entries=None):
    """تقرير حتمي 025 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'بطاقة'),
        'الملخص 01: ' + format_count(total + 1, 'ملف'),
        'التراجع 02: ' + format_count(total + 2, 'أمر'),
        'الترتيب 03: ' + format_count(total + 3, 'رسالة'),
        'العرض 04: ' + format_count(total + 4, 'مهمة'),
        'الفرز 05: ' + format_count(total + 5, 'دقيقة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_026(entries=None):
    """تقرير حتمي 026 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'ملف'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'سطر'),
        'المسح 02: ' + format_count(total + 2, 'مهمة'),
        'الإخفاء 03: ' + format_count(total + 3, 'بطاقة'),
        'الترتيب 04: ' + format_count(total + 4, 'مهمة'),
        'المسح 05: ' + format_count(total + 5, 'ملف'),
        'تم 06: ' + format_count(total + 6, 'ملف'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_027(entries=None):
    """تقرير حتمي 027 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'ملف'),
        'الترتيب 01: ' + format_count(total + 1, 'مهمة'),
        'الإخفاء 02: ' + format_count(total + 2, 'أمر'),
        'التحديث 03: ' + format_count(total + 3, 'تنبيه'),
        'أقل 04: ' + format_count(total + 4, 'رسالة'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_insights_028(entries=None):
    """تقرير حتمي 028 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'دقيقة'),
        'تم 01: ' + format_count(total + 1, 'رسالة'),
        'البحث 02: ' + format_count(total + 2, 'رسالة'),
        'التأكيد 03: ' + format_count(total + 3, 'أمر'),
        'التصفية 04: ' + format_count(total + 4, 'دقيقة'),
        'البحث 05: ' + format_count(total + 5, 'مهمة'),
        'الإخفاء 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'MemoryInsights00Card', 'MemoryInsights01Card', 'MemoryInsights02Card', '_report_insights_001', '_report_insights_002', '_report_insights_003', '_report_insights_004', '_report_insights_005', '_report_insights_006', '_report_insights_007', '_report_insights_008', '_report_insights_009', '_report_insights_010', '_report_insights_011', '_report_insights_012', '_report_insights_013', '_report_insights_014', '_report_insights_015', '_report_insights_016', '_report_insights_017', '_report_insights_018', '_report_insights_019', '_report_insights_020', '_report_insights_021', '_report_insights_022', '_report_insights_023', '_report_insights_024', '_report_insights_025', '_report_insights_026', '_report_insights_027', '_report_insights_028']
