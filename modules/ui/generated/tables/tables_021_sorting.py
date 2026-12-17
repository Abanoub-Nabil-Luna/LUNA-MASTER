# -*- coding: utf-8 -*-
"""مكونات واجهة الجداول — حزمة sorting رقم 21.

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
DEFAULTS = {'فشل': 56, 'الطي': 53, 'العرض': 87, 'الترتيب': 7, 'الحفظ': 22}
LABELS = {'action': 'المزيد', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'دقيقة'}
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


class TablesSorting00Card(QFrame):
    """بطاقة الجداول — sorting، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الجداول · sorting 21 · بانتظار المراجعة'):
        super().__init__(parent)
        self.setObjectName('luna_gen_tables_sorting_21_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'sorting'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_tables_sorting_21_00_header')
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


class TablesSorting01Card(QFrame):
    """بطاقة الجداول — sorting، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الجداول · sorting 21 · الترتيب'):
        super().__init__(parent)
        self.setObjectName('luna_gen_tables_sorting_21_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'sorting'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_tables_sorting_21_01_header')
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


class TablesSorting02Card(QFrame):
    """بطاقة الجداول — sorting، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الجداول · sorting 21 · الترتيب'):
        super().__init__(parent)
        self.setObjectName('luna_gen_tables_sorting_21_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'sorting'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_tables_sorting_21_02_header')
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



def _report_sorting_001(entries=None):
    """تقرير حتمي 001 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'دقيقة'),
        'الحفظ 01: ' + format_count(total + 1, 'ملف'),
        'الحالة 02: ' + format_count(total + 2, 'رسالة'),
        'البحث 03: ' + format_count(total + 3, 'أمر'),
        'أقل 04: ' + format_count(total + 4, 'مهمة'),
        'البحث 05: ' + format_count(total + 5, 'تنبيه'),
        'التصفية 06: ' + format_count(total + 6, 'مهمة'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'ملف'),
        'الاسترجاع 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_002(entries=None):
    """تقرير حتمي 002 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'أمر'),
        'فشل 01: ' + format_count(total + 1, 'ملف'),
        'التوسيع 02: ' + format_count(total + 2, 'دقيقة'),
        'التفاصيل 03: ' + format_count(total + 3, 'تنبيه'),
        'التأكيد 04: ' + format_count(total + 4, 'رسالة'),
        'البحث 05: ' + format_count(total + 5, 'بطاقة'),
        'المزيد 06: ' + format_count(total + 6, 'دقيقة'),
        'المسح 07: ' + format_count(total + 7, 'دقيقة'),
        'الفرز 08: ' + format_count(total + 8, 'ملف'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_003(entries=None):
    """تقرير حتمي 003 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'دقيقة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'أمر'),
        'البحث 02: ' + format_count(total + 2, 'رسالة'),
        'المسح 03: ' + format_count(total + 3, 'تنبيه'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'رسالة'),
        'التفاصيل 05: ' + format_count(total + 5, 'ملف'),
        'أقل 06: ' + format_count(total + 6, 'سطر'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_004(entries=None):
    """تقرير حتمي 004 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'سطر'),
        'الإجراء 01: ' + format_count(total + 1, 'بطاقة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'رسالة'),
        'الإخفاء 03: ' + format_count(total + 3, 'رسالة'),
        'العرض 04: ' + format_count(total + 4, 'سطر'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'بطاقة'),
        'الحفظ 06: ' + format_count(total + 6, 'دقيقة'),
        'التأكيد 07: ' + format_count(total + 7, 'ملف'),
        'التأكيد 08: ' + format_count(total + 8, 'رسالة'),
        'التصفية 09: ' + format_count(total + 9, 'ملف'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_005(entries=None):
    """تقرير حتمي 005 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'دقيقة'),
        'التأكيد 01: ' + format_count(total + 1, 'أمر'),
        'الحفظ 02: ' + format_count(total + 2, 'دقيقة'),
        'الملخص 03: ' + format_count(total + 3, 'بطاقة'),
        'الإجراء 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_006(entries=None):
    """تقرير حتمي 006 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'ملف'),
        'تم 01: ' + format_count(total + 1, 'دقيقة'),
        'الطي 02: ' + format_count(total + 2, 'رسالة'),
        'تم 03: ' + format_count(total + 3, 'ملف'),
        'الإجراء 04: ' + format_count(total + 4, 'سطر'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_007(entries=None):
    """تقرير حتمي 007 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'أمر'),
        'المسح 01: ' + format_count(total + 1, 'تنبيه'),
        'الإجراء 02: ' + format_count(total + 2, 'دقيقة'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'تنبيه'),
        'الترتيب 04: ' + format_count(total + 4, 'سطر'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'مهمة'),
        'التأكيد 06: ' + format_count(total + 6, 'دقيقة'),
        'التفاصيل 07: ' + format_count(total + 7, 'أمر'),
        'بانتظار المراجعة 08: ' + format_count(total + 8, 'ملف'),
        'الترتيب 09: ' + format_count(total + 9, 'رسالة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_008(entries=None):
    """تقرير حتمي 008 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'ملف'),
        'الاسترجاع 01: ' + format_count(total + 1, 'أمر'),
        'الإجراء 02: ' + format_count(total + 2, 'بطاقة'),
        'الترتيب 03: ' + format_count(total + 3, 'دقيقة'),
        'الإجراء 04: ' + format_count(total + 4, 'دقيقة'),
        'التراجع 05: ' + format_count(total + 5, 'سطر'),
        'الحالة 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_009(entries=None):
    """تقرير حتمي 009 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'سطر'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'تنبيه'),
        'الإجراء 02: ' + format_count(total + 2, 'أمر'),
        'التوسيع 03: ' + format_count(total + 3, 'رسالة'),
        'المسح 04: ' + format_count(total + 4, 'ملف'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_010(entries=None):
    """تقرير حتمي 010 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'مهمة'),
        'التوسيع 01: ' + format_count(total + 1, 'مهمة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'تنبيه'),
        'فشل 03: ' + format_count(total + 3, 'أمر'),
        'الفرز 04: ' + format_count(total + 4, 'رسالة'),
        'التأكيد 05: ' + format_count(total + 5, 'مهمة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_011(entries=None):
    """تقرير حتمي 011 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'ملف'),
        'المزيد 01: ' + format_count(total + 1, 'ملف'),
        'العرض 02: ' + format_count(total + 2, 'تنبيه'),
        'الاسترجاع 03: ' + format_count(total + 3, 'تنبيه'),
        'الاسترجاع 04: ' + format_count(total + 4, 'أمر'),
        'التحديث 05: ' + format_count(total + 5, 'رسالة'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'سطر'),
        'العرض 07: ' + format_count(total + 7, 'رسالة'),
        'العرض 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_012(entries=None):
    """تقرير حتمي 012 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'رسالة'),
        'التصفية 01: ' + format_count(total + 1, 'ملف'),
        'التفاصيل 02: ' + format_count(total + 2, 'دقيقة'),
        'الفرز 03: ' + format_count(total + 3, 'بطاقة'),
        'التأكيد 04: ' + format_count(total + 4, 'سطر'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_013(entries=None):
    """تقرير حتمي 013 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'ملف'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'أمر'),
        'التصفية 02: ' + format_count(total + 2, 'بطاقة'),
        'العرض 03: ' + format_count(total + 3, 'تنبيه'),
        'الحالة 04: ' + format_count(total + 4, 'رسالة'),
        'الإخفاء 05: ' + format_count(total + 5, 'دقيقة'),
        'التراجع 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_014(entries=None):
    """تقرير حتمي 014 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'تنبيه'),
        'التراجع 01: ' + format_count(total + 1, 'بطاقة'),
        'الحالة 02: ' + format_count(total + 2, 'أمر'),
        'الطي 03: ' + format_count(total + 3, 'رسالة'),
        'الترتيب 04: ' + format_count(total + 4, 'مهمة'),
        'التصفية 05: ' + format_count(total + 5, 'مهمة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_015(entries=None):
    """تقرير حتمي 015 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'مهمة'),
        'الإخفاء 01: ' + format_count(total + 1, 'دقيقة'),
        'الإجراء 02: ' + format_count(total + 2, 'تنبيه'),
        'فشل 03: ' + format_count(total + 3, 'بطاقة'),
        'التراجع 04: ' + format_count(total + 4, 'بطاقة'),
        'الإجراء 05: ' + format_count(total + 5, 'سطر'),
        'الحفظ 06: ' + format_count(total + 6, 'دقيقة'),
        'أقل 07: ' + format_count(total + 7, 'تنبيه'),
        'التوسيع 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_016(entries=None):
    """تقرير حتمي 016 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'دقيقة'),
        'الإجراء 01: ' + format_count(total + 1, 'سطر'),
        'الطي 02: ' + format_count(total + 2, 'سطر'),
        'التصفية 03: ' + format_count(total + 3, 'أمر'),
        'التراجع 04: ' + format_count(total + 4, 'مهمة'),
        'الفرز 05: ' + format_count(total + 5, 'رسالة'),
        'الحفظ 06: ' + format_count(total + 6, 'مهمة'),
        'الفرز 07: ' + format_count(total + 7, 'مهمة'),
        'التراجع 08: ' + format_count(total + 8, 'بطاقة'),
        'الحالة 09: ' + format_count(total + 9, 'ملف'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_017(entries=None):
    """تقرير حتمي 017 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'مهمة'),
        'العرض 01: ' + format_count(total + 1, 'بطاقة'),
        'التوسيع 02: ' + format_count(total + 2, 'رسالة'),
        'فشل 03: ' + format_count(total + 3, 'سطر'),
        'المزيد 04: ' + format_count(total + 4, 'رسالة'),
        'التصفية 05: ' + format_count(total + 5, 'دقيقة'),
        'أقل 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_018(entries=None):
    """تقرير حتمي 018 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'تنبيه'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'مهمة'),
        'فشل 02: ' + format_count(total + 2, 'أمر'),
        'المسح 03: ' + format_count(total + 3, 'مهمة'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'بطاقة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_019(entries=None):
    """تقرير حتمي 019 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'سطر'),
        'التفاصيل 01: ' + format_count(total + 1, 'ملف'),
        'المسح 02: ' + format_count(total + 2, 'تنبيه'),
        'التحديث 03: ' + format_count(total + 3, 'تنبيه'),
        'أقل 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_020(entries=None):
    """تقرير حتمي 020 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'بطاقة'),
        'التحديث 01: ' + format_count(total + 1, 'رسالة'),
        'العرض 02: ' + format_count(total + 2, 'دقيقة'),
        'الحفظ 03: ' + format_count(total + 3, 'دقيقة'),
        'أقل 04: ' + format_count(total + 4, 'أمر'),
        'المزيد 05: ' + format_count(total + 5, 'ملف'),
        'الإجراء 06: ' + format_count(total + 6, 'مهمة'),
        'أقل 07: ' + format_count(total + 7, 'تنبيه'),
        'الإجراء 08: ' + format_count(total + 8, 'بطاقة'),
        'التحديث 09: ' + format_count(total + 9, 'رسالة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_021(entries=None):
    """تقرير حتمي 021 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'سطر'),
        'المسح 01: ' + format_count(total + 1, 'ملف'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'ملف'),
        'التأكيد 03: ' + format_count(total + 3, 'رسالة'),
        'التصفية 04: ' + format_count(total + 4, 'رسالة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_022(entries=None):
    """تقرير حتمي 022 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'مهمة'),
        'الترتيب 01: ' + format_count(total + 1, 'أمر'),
        'التراجع 02: ' + format_count(total + 2, 'بطاقة'),
        'الطي 03: ' + format_count(total + 3, 'مهمة'),
        'الملخص 04: ' + format_count(total + 4, 'دقيقة'),
        'التفاصيل 05: ' + format_count(total + 5, 'دقيقة'),
        'التفاصيل 06: ' + format_count(total + 6, 'ملف'),
        'التراجع 07: ' + format_count(total + 7, 'تنبيه'),
        'التفاصيل 08: ' + format_count(total + 8, 'دقيقة'),
        'الإجراء 09: ' + format_count(total + 9, 'مهمة'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_023(entries=None):
    """تقرير حتمي 023 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'مهمة'),
        'المزيد 01: ' + format_count(total + 1, 'مهمة'),
        'الطي 02: ' + format_count(total + 2, 'سطر'),
        'التصفية 03: ' + format_count(total + 3, 'تنبيه'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'ملف'),
        'التوسيع 05: ' + format_count(total + 5, 'مهمة'),
        'الإجراء 06: ' + format_count(total + 6, 'دقيقة'),
        'الفرز 07: ' + format_count(total + 7, 'سطر'),
        'جارٍ التنفيذ 08: ' + format_count(total + 8, 'أمر'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_024(entries=None):
    """تقرير حتمي 024 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'دقيقة'),
        'الملخص 01: ' + format_count(total + 1, 'تنبيه'),
        'الحالة 02: ' + format_count(total + 2, 'أمر'),
        'البحث 03: ' + format_count(total + 3, 'رسالة'),
        'التفاصيل 04: ' + format_count(total + 4, 'أمر'),
        'الإخفاء 05: ' + format_count(total + 5, 'بطاقة'),
        'التفاصيل 06: ' + format_count(total + 6, 'سطر'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'مهمة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_025(entries=None):
    """تقرير حتمي 025 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'رسالة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'أمر'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'رسالة'),
        'البحث 03: ' + format_count(total + 3, 'بطاقة'),
        'تم 04: ' + format_count(total + 4, 'رسالة'),
        'التوسيع 05: ' + format_count(total + 5, 'أمر'),
        'الملخص 06: ' + format_count(total + 6, 'سطر'),
        'أقل 07: ' + format_count(total + 7, 'أمر'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_026(entries=None):
    """تقرير حتمي 026 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'بطاقة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'رسالة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'دقيقة'),
        'العرض 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_sorting_027(entries=None):
    """تقرير حتمي 027 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'دقيقة'),
        'التفاصيل 01: ' + format_count(total + 1, 'ملف'),
        'التصفية 02: ' + format_count(total + 2, 'مهمة'),
        'التراجع 03: ' + format_count(total + 3, 'سطر'),
        'المسح 04: ' + format_count(total + 4, 'تنبيه'),
        'التحديث 05: ' + format_count(total + 5, 'أمر'),
        'الحالة 06: ' + format_count(total + 6, 'تنبيه'),
        'البحث 07: ' + format_count(total + 7, 'مهمة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'TablesSorting00Card', 'TablesSorting01Card', 'TablesSorting02Card', '_report_sorting_001', '_report_sorting_002', '_report_sorting_003', '_report_sorting_004', '_report_sorting_005', '_report_sorting_006', '_report_sorting_007', '_report_sorting_008', '_report_sorting_009', '_report_sorting_010', '_report_sorting_011', '_report_sorting_012', '_report_sorting_013', '_report_sorting_014', '_report_sorting_015', '_report_sorting_016', '_report_sorting_017', '_report_sorting_018', '_report_sorting_019', '_report_sorting_020', '_report_sorting_021', '_report_sorting_022', '_report_sorting_023', '_report_sorting_024', '_report_sorting_025', '_report_sorting_026', '_report_sorting_027']
