# -*- coding: utf-8 -*-
"""مكونات واجهة الجداول — حزمة selection رقم 10.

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
DEFAULTS = {'جارٍ_التنفيذ': 33, 'التصفية': 72, 'الفرز': 61, 'البحث': 49, 'الحالة': 92}
LABELS = {'action': 'التأكيد', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'بطاقة'}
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


class TablesSelection00Card(QFrame):
    """بطاقة الجداول — selection، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الجداول · selection 10 · التفاصيل'):
        super().__init__(parent)
        self.setObjectName('luna_gen_tables_selection_10_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'selection'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_tables_selection_10_00_header')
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


class TablesSelection01Card(QFrame):
    """بطاقة الجداول — selection، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الجداول · selection 10 · التصفية'):
        super().__init__(parent)
        self.setObjectName('luna_gen_tables_selection_10_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'selection'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_tables_selection_10_01_header')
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


class TablesSelection02Card(QFrame):
    """بطاقة الجداول — selection، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الجداول · selection 10 · الفرز'):
        super().__init__(parent)
        self.setObjectName('luna_gen_tables_selection_10_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'selection'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_tables_selection_10_02_header')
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



def _report_selection_001(entries=None):
    """تقرير حتمي 001 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'مهمة'),
        'الحفظ 01: ' + format_count(total + 1, 'بطاقة'),
        'الترتيب 02: ' + format_count(total + 2, 'تنبيه'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'رسالة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_002(entries=None):
    """تقرير حتمي 002 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'تنبيه'),
        'الملخص 01: ' + format_count(total + 1, 'دقيقة'),
        'المسح 02: ' + format_count(total + 2, 'تنبيه'),
        'أقل 03: ' + format_count(total + 3, 'بطاقة'),
        'التفاصيل 04: ' + format_count(total + 4, 'سطر'),
        'الاسترجاع 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_003(entries=None):
    """تقرير حتمي 003 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'رسالة'),
        'التفاصيل 01: ' + format_count(total + 1, 'دقيقة'),
        'الإخفاء 02: ' + format_count(total + 2, 'سطر'),
        'تم 03: ' + format_count(total + 3, 'دقيقة'),
        'فشل 04: ' + format_count(total + 4, 'مهمة'),
        'التوسيع 05: ' + format_count(total + 5, 'سطر'),
        'أقل 06: ' + format_count(total + 6, 'تنبيه'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_004(entries=None):
    """تقرير حتمي 004 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'مهمة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'رسالة'),
        'البحث 02: ' + format_count(total + 2, 'بطاقة'),
        'الحالة 03: ' + format_count(total + 3, 'رسالة'),
        'الملخص 04: ' + format_count(total + 4, 'بطاقة'),
        'الفرز 05: ' + format_count(total + 5, 'سطر'),
        'الملخص 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_005(entries=None):
    """تقرير حتمي 005 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'دقيقة'),
        'المزيد 01: ' + format_count(total + 1, 'مهمة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'سطر'),
        'أقل 03: ' + format_count(total + 3, 'سطر'),
        'أقل 04: ' + format_count(total + 4, 'مهمة'),
        'الملخص 05: ' + format_count(total + 5, 'سطر'),
        'فشل 06: ' + format_count(total + 6, 'بطاقة'),
        'التحديث 07: ' + format_count(total + 7, 'دقيقة'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_006(entries=None):
    """تقرير حتمي 006 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'سطر'),
        'الاسترجاع 01: ' + format_count(total + 1, 'سطر'),
        'الطي 02: ' + format_count(total + 2, 'مهمة'),
        'الحفظ 03: ' + format_count(total + 3, 'بطاقة'),
        'المزيد 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_007(entries=None):
    """تقرير حتمي 007 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'مهمة'),
        'الطي 01: ' + format_count(total + 1, 'رسالة'),
        'التأكيد 02: ' + format_count(total + 2, 'تنبيه'),
        'التأكيد 03: ' + format_count(total + 3, 'سطر'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_008(entries=None):
    """تقرير حتمي 008 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'سطر'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'بطاقة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'دقيقة'),
        'أقل 03: ' + format_count(total + 3, 'ملف'),
        'التصفية 04: ' + format_count(total + 4, 'أمر'),
        'المسح 05: ' + format_count(total + 5, 'دقيقة'),
        'البحث 06: ' + format_count(total + 6, 'تنبيه'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_009(entries=None):
    """تقرير حتمي 009 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'ملف'),
        'الإخفاء 01: ' + format_count(total + 1, 'سطر'),
        'الحفظ 02: ' + format_count(total + 2, 'دقيقة'),
        'الفرز 03: ' + format_count(total + 3, 'دقيقة'),
        'الاسترجاع 04: ' + format_count(total + 4, 'دقيقة'),
        'الملخص 05: ' + format_count(total + 5, 'مهمة'),
        'المسح 06: ' + format_count(total + 6, 'ملف'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_010(entries=None):
    """تقرير حتمي 010 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'سطر'),
        'الطي 01: ' + format_count(total + 1, 'أمر'),
        'التحديث 02: ' + format_count(total + 2, 'تنبيه'),
        'الإخفاء 03: ' + format_count(total + 3, 'رسالة'),
        'العرض 04: ' + format_count(total + 4, 'مهمة'),
        'التوسيع 05: ' + format_count(total + 5, 'دقيقة'),
        'الإجراء 06: ' + format_count(total + 6, 'سطر'),
        'الحفظ 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_011(entries=None):
    """تقرير حتمي 011 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'ملف'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'مهمة'),
        'الملخص 02: ' + format_count(total + 2, 'ملف'),
        'العرض 03: ' + format_count(total + 3, 'سطر'),
        'أقل 04: ' + format_count(total + 4, 'تنبيه'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_012(entries=None):
    """تقرير حتمي 012 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'سطر'),
        'التأكيد 01: ' + format_count(total + 1, 'ملف'),
        'الحفظ 02: ' + format_count(total + 2, 'ملف'),
        'الترتيب 03: ' + format_count(total + 3, 'سطر'),
        'الاسترجاع 04: ' + format_count(total + 4, 'بطاقة'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_013(entries=None):
    """تقرير حتمي 013 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'سطر'),
        'أقل 01: ' + format_count(total + 1, 'سطر'),
        'الاسترجاع 02: ' + format_count(total + 2, 'سطر'),
        'المزيد 03: ' + format_count(total + 3, 'تنبيه'),
        'الإجراء 04: ' + format_count(total + 4, 'ملف'),
        'تم 05: ' + format_count(total + 5, 'ملف'),
        'الإخفاء 06: ' + format_count(total + 6, 'مهمة'),
        'الإجراء 07: ' + format_count(total + 7, 'تنبيه'),
        'تم 08: ' + format_count(total + 8, 'أمر'),
        'الإخفاء 09: ' + format_count(total + 9, 'دقيقة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_014(entries=None):
    """تقرير حتمي 014 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'تنبيه'),
        'أقل 01: ' + format_count(total + 1, 'مهمة'),
        'الإجراء 02: ' + format_count(total + 2, 'مهمة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'مهمة'),
        'التحديث 04: ' + format_count(total + 4, 'أمر'),
        'الحفظ 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_015(entries=None):
    """تقرير حتمي 015 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'دقيقة'),
        'الطي 01: ' + format_count(total + 1, 'رسالة'),
        'المزيد 02: ' + format_count(total + 2, 'بطاقة'),
        'أقل 03: ' + format_count(total + 3, 'مهمة'),
        'الإجراء 04: ' + format_count(total + 4, 'بطاقة'),
        'الإجراء 05: ' + format_count(total + 5, 'رسالة'),
        'الاسترجاع 06: ' + format_count(total + 6, 'تنبيه'),
        'أقل 07: ' + format_count(total + 7, 'أمر'),
        'التفاصيل 08: ' + format_count(total + 8, 'دقيقة'),
        'التوسيع 09: ' + format_count(total + 9, 'دقيقة'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_016(entries=None):
    """تقرير حتمي 016 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'رسالة'),
        'التوسيع 01: ' + format_count(total + 1, 'أمر'),
        'فشل 02: ' + format_count(total + 2, 'تنبيه'),
        'الاسترجاع 03: ' + format_count(total + 3, 'سطر'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_017(entries=None):
    """تقرير حتمي 017 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'رسالة'),
        'المزيد 01: ' + format_count(total + 1, 'بطاقة'),
        'التصفية 02: ' + format_count(total + 2, 'دقيقة'),
        'البحث 03: ' + format_count(total + 3, 'مهمة'),
        'التصفية 04: ' + format_count(total + 4, 'تنبيه'),
        'التوسيع 05: ' + format_count(total + 5, 'دقيقة'),
        'فشل 06: ' + format_count(total + 6, 'بطاقة'),
        'الإجراء 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_018(entries=None):
    """تقرير حتمي 018 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'رسالة'),
        'الإخفاء 01: ' + format_count(total + 1, 'رسالة'),
        'الترتيب 02: ' + format_count(total + 2, 'تنبيه'),
        'الحالة 03: ' + format_count(total + 3, 'بطاقة'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'بطاقة'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'رسالة'),
        'التراجع 06: ' + format_count(total + 6, 'تنبيه'),
        'التصفية 07: ' + format_count(total + 7, 'أمر'),
        'أقل 08: ' + format_count(total + 8, 'أمر'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_019(entries=None):
    """تقرير حتمي 019 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'سطر'),
        'الحفظ 01: ' + format_count(total + 1, 'رسالة'),
        'الطي 02: ' + format_count(total + 2, 'رسالة'),
        'الطي 03: ' + format_count(total + 3, 'بطاقة'),
        'البحث 04: ' + format_count(total + 4, 'بطاقة'),
        'العرض 05: ' + format_count(total + 5, 'سطر'),
        'التراجع 06: ' + format_count(total + 6, 'مهمة'),
        'التأكيد 07: ' + format_count(total + 7, 'مهمة'),
        'التوسيع 08: ' + format_count(total + 8, 'أمر'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_020(entries=None):
    """تقرير حتمي 020 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'سطر'),
        'البحث 01: ' + format_count(total + 1, 'ملف'),
        'فشل 02: ' + format_count(total + 2, 'مهمة'),
        'البحث 03: ' + format_count(total + 3, 'أمر'),
        'الترتيب 04: ' + format_count(total + 4, 'أمر'),
        'الطي 05: ' + format_count(total + 5, 'رسالة'),
        'الملخص 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_021(entries=None):
    """تقرير حتمي 021 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'سطر'),
        'الفرز 01: ' + format_count(total + 1, 'ملف'),
        'الإخفاء 02: ' + format_count(total + 2, 'دقيقة'),
        'التصفية 03: ' + format_count(total + 3, 'سطر'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_022(entries=None):
    """تقرير حتمي 022 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'سطر'),
        'المسح 01: ' + format_count(total + 1, 'تنبيه'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'سطر'),
        'المزيد 03: ' + format_count(total + 3, 'مهمة'),
        'البحث 04: ' + format_count(total + 4, 'سطر'),
        'الاسترجاع 05: ' + format_count(total + 5, 'تنبيه'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'دقيقة'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_023(entries=None):
    """تقرير حتمي 023 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'مهمة'),
        'الفرز 01: ' + format_count(total + 1, 'أمر'),
        'الحالة 02: ' + format_count(total + 2, 'دقيقة'),
        'الطي 03: ' + format_count(total + 3, 'رسالة'),
        'الملخص 04: ' + format_count(total + 4, 'بطاقة'),
        'الملخص 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_024(entries=None):
    """تقرير حتمي 024 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'أمر'),
        'العرض 01: ' + format_count(total + 1, 'أمر'),
        'التصفية 02: ' + format_count(total + 2, 'رسالة'),
        'العرض 03: ' + format_count(total + 3, 'دقيقة'),
        'الملخص 04: ' + format_count(total + 4, 'دقيقة'),
        'الفرز 05: ' + format_count(total + 5, 'رسالة'),
        'التحديث 06: ' + format_count(total + 6, 'تنبيه'),
        'التوسيع 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_025(entries=None):
    """تقرير حتمي 025 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'مهمة'),
        'العرض 01: ' + format_count(total + 1, 'أمر'),
        'التحديث 02: ' + format_count(total + 2, 'رسالة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'تنبيه'),
        'أقل 04: ' + format_count(total + 4, 'ملف'),
        'الإجراء 05: ' + format_count(total + 5, 'ملف'),
        'الترتيب 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_026(entries=None):
    """تقرير حتمي 026 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'سطر'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'أمر'),
        'العرض 02: ' + format_count(total + 2, 'دقيقة'),
        'فشل 03: ' + format_count(total + 3, 'رسالة'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_027(entries=None):
    """تقرير حتمي 027 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'رسالة'),
        'التأكيد 01: ' + format_count(total + 1, 'مهمة'),
        'الطي 02: ' + format_count(total + 2, 'بطاقة'),
        'التوسيع 03: ' + format_count(total + 3, 'أمر'),
        'العرض 04: ' + format_count(total + 4, 'تنبيه'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'دقيقة'),
        'تم 06: ' + format_count(total + 6, 'ملف'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_selection_028(entries=None):
    """تقرير حتمي 028 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'دقيقة'),
        'العرض 01: ' + format_count(total + 1, 'ملف'),
        'التفاصيل 02: ' + format_count(total + 2, 'مهمة'),
        'الحفظ 03: ' + format_count(total + 3, 'ملف'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'TablesSelection00Card', 'TablesSelection01Card', 'TablesSelection02Card', '_report_selection_001', '_report_selection_002', '_report_selection_003', '_report_selection_004', '_report_selection_005', '_report_selection_006', '_report_selection_007', '_report_selection_008', '_report_selection_009', '_report_selection_010', '_report_selection_011', '_report_selection_012', '_report_selection_013', '_report_selection_014', '_report_selection_015', '_report_selection_016', '_report_selection_017', '_report_selection_018', '_report_selection_019', '_report_selection_020', '_report_selection_021', '_report_selection_022', '_report_selection_023', '_report_selection_024', '_report_selection_025', '_report_selection_026', '_report_selection_027', '_report_selection_028']
