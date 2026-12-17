# -*- coding: utf-8 -*-
"""مكونات واجهة الجداول — حزمة delegates رقم 20.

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
DEFAULTS = {'البحث': 8, 'التأكيد': 27, 'أقل': 43, 'فشل': 4, 'الإخفاء': 99, 'الحفظ': 61, 'الترتيب': 33}
LABELS = {'action': 'العرض', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'رسالة'}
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


class TablesDelegates00Card(QFrame):
    """بطاقة الجداول — delegates، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الجداول · delegates 20 · جارٍ التنفيذ'):
        super().__init__(parent)
        self.setObjectName('luna_gen_tables_delegates_20_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'delegates'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_tables_delegates_20_00_header')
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


class TablesDelegates01Card(QFrame):
    """بطاقة الجداول — delegates، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الجداول · delegates 20 · التوسيع'):
        super().__init__(parent)
        self.setObjectName('luna_gen_tables_delegates_20_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'delegates'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_tables_delegates_20_01_header')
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


class TablesDelegates02Card(QFrame):
    """بطاقة الجداول — delegates، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الجداول · delegates 20 · التصفية'):
        super().__init__(parent)
        self.setObjectName('luna_gen_tables_delegates_20_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'delegates'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_tables_delegates_20_02_header')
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



def _report_delegates_001(entries=None):
    """تقرير حتمي 001 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'سطر'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'سطر'),
        'التوسيع 02: ' + format_count(total + 2, 'مهمة'),
        'التوسيع 03: ' + format_count(total + 3, 'ملف'),
        'العرض 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_002(entries=None):
    """تقرير حتمي 002 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'سطر'),
        'المزيد 01: ' + format_count(total + 1, 'أمر'),
        'التفاصيل 02: ' + format_count(total + 2, 'بطاقة'),
        'المسح 03: ' + format_count(total + 3, 'أمر'),
        'تم 04: ' + format_count(total + 4, 'رسالة'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_003(entries=None):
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
        'التوسيع 01: ' + format_count(total + 1, 'أمر'),
        'أقل 02: ' + format_count(total + 2, 'ملف'),
        'الحفظ 03: ' + format_count(total + 3, 'رسالة'),
        'الملخص 04: ' + format_count(total + 4, 'ملف'),
        'فشل 05: ' + format_count(total + 5, 'أمر'),
        'الحالة 06: ' + format_count(total + 6, 'تنبيه'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_004(entries=None):
    """تقرير حتمي 004 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'مهمة'),
        'الملخص 01: ' + format_count(total + 1, 'أمر'),
        'الحالة 02: ' + format_count(total + 2, 'أمر'),
        'تم 03: ' + format_count(total + 3, 'سطر'),
        'الإخفاء 04: ' + format_count(total + 4, 'مهمة'),
        'الملخص 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_005(entries=None):
    """تقرير حتمي 005 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'بطاقة'),
        'التراجع 01: ' + format_count(total + 1, 'تنبيه'),
        'الإخفاء 02: ' + format_count(total + 2, 'ملف'),
        'التفاصيل 03: ' + format_count(total + 3, 'بطاقة'),
        'المزيد 04: ' + format_count(total + 4, 'ملف'),
        'التحديث 05: ' + format_count(total + 5, 'مهمة'),
        'الإجراء 06: ' + format_count(total + 6, 'ملف'),
        'الطي 07: ' + format_count(total + 7, 'ملف'),
        'الفرز 08: ' + format_count(total + 8, 'أمر'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_006(entries=None):
    """تقرير حتمي 006 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'ملف'),
        'الحفظ 01: ' + format_count(total + 1, 'دقيقة'),
        'المسح 02: ' + format_count(total + 2, 'بطاقة'),
        'الطي 03: ' + format_count(total + 3, 'ملف'),
        'الحالة 04: ' + format_count(total + 4, 'مهمة'),
        'التفاصيل 05: ' + format_count(total + 5, 'دقيقة'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'دقيقة'),
        'الترتيب 07: ' + format_count(total + 7, 'بطاقة'),
        'التأكيد 08: ' + format_count(total + 8, 'مهمة'),
        'المزيد 09: ' + format_count(total + 9, 'أمر'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_007(entries=None):
    """تقرير حتمي 007 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'ملف'),
        'البحث 01: ' + format_count(total + 1, 'ملف'),
        'الترتيب 02: ' + format_count(total + 2, 'أمر'),
        'التأكيد 03: ' + format_count(total + 3, 'بطاقة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_008(entries=None):
    """تقرير حتمي 008 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'تنبيه'),
        'الاسترجاع 01: ' + format_count(total + 1, 'بطاقة'),
        'الفرز 02: ' + format_count(total + 2, 'ملف'),
        'التأكيد 03: ' + format_count(total + 3, 'سطر'),
        'العرض 04: ' + format_count(total + 4, 'رسالة'),
        'التأكيد 05: ' + format_count(total + 5, 'رسالة'),
        'العرض 06: ' + format_count(total + 6, 'رسالة'),
        'البحث 07: ' + format_count(total + 7, 'سطر'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_009(entries=None):
    """تقرير حتمي 009 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'دقيقة'),
        'التصفية 01: ' + format_count(total + 1, 'أمر'),
        'الطي 02: ' + format_count(total + 2, 'أمر'),
        'المزيد 03: ' + format_count(total + 3, 'تنبيه'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_010(entries=None):
    """تقرير حتمي 010 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'تنبيه'),
        'العرض 01: ' + format_count(total + 1, 'رسالة'),
        'التوسيع 02: ' + format_count(total + 2, 'أمر'),
        'التوسيع 03: ' + format_count(total + 3, 'مهمة'),
        'الحالة 04: ' + format_count(total + 4, 'مهمة'),
        'المزيد 05: ' + format_count(total + 5, 'أمر'),
        'الملخص 06: ' + format_count(total + 6, 'بطاقة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_011(entries=None):
    """تقرير حتمي 011 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'بطاقة'),
        'الفرز 01: ' + format_count(total + 1, 'أمر'),
        'الاسترجاع 02: ' + format_count(total + 2, 'تنبيه'),
        'تم 03: ' + format_count(total + 3, 'رسالة'),
        'الطي 04: ' + format_count(total + 4, 'سطر'),
        'الحالة 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_012(entries=None):
    """تقرير حتمي 012 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'ملف'),
        'الإجراء 01: ' + format_count(total + 1, 'رسالة'),
        'المسح 02: ' + format_count(total + 2, 'أمر'),
        'الترتيب 03: ' + format_count(total + 3, 'بطاقة'),
        'التأكيد 04: ' + format_count(total + 4, 'دقيقة'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_013(entries=None):
    """تقرير حتمي 013 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'دقيقة'),
        'التصفية 01: ' + format_count(total + 1, 'ملف'),
        'المزيد 02: ' + format_count(total + 2, 'تنبيه'),
        'أقل 03: ' + format_count(total + 3, 'رسالة'),
        'المسح 04: ' + format_count(total + 4, 'تنبيه'),
        'فشل 05: ' + format_count(total + 5, 'تنبيه'),
        'التفاصيل 06: ' + format_count(total + 6, 'بطاقة'),
        'الطي 07: ' + format_count(total + 7, 'دقيقة'),
        'البحث 08: ' + format_count(total + 8, 'أمر'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_014(entries=None):
    """تقرير حتمي 014 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'ملف'),
        'الاسترجاع 01: ' + format_count(total + 1, 'رسالة'),
        'الحالة 02: ' + format_count(total + 2, 'ملف'),
        'التراجع 03: ' + format_count(total + 3, 'بطاقة'),
        'التحديث 04: ' + format_count(total + 4, 'رسالة'),
        'الملخص 05: ' + format_count(total + 5, 'مهمة'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_015(entries=None):
    """تقرير حتمي 015 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'بطاقة'),
        'الإجراء 01: ' + format_count(total + 1, 'أمر'),
        'التوسيع 02: ' + format_count(total + 2, 'سطر'),
        'المزيد 03: ' + format_count(total + 3, 'رسالة'),
        'التصفية 04: ' + format_count(total + 4, 'رسالة'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_016(entries=None):
    """تقرير حتمي 016 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'تنبيه'),
        'الترتيب 01: ' + format_count(total + 1, 'ملف'),
        'الحفظ 02: ' + format_count(total + 2, 'أمر'),
        'المزيد 03: ' + format_count(total + 3, 'سطر'),
        'التأكيد 04: ' + format_count(total + 4, 'دقيقة'),
        'الترتيب 05: ' + format_count(total + 5, 'رسالة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_017(entries=None):
    """تقرير حتمي 017 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'مهمة'),
        'فشل 01: ' + format_count(total + 1, 'رسالة'),
        'فشل 02: ' + format_count(total + 2, 'ملف'),
        'الإجراء 03: ' + format_count(total + 3, 'ملف'),
        'الترتيب 04: ' + format_count(total + 4, 'مهمة'),
        'الإخفاء 05: ' + format_count(total + 5, 'أمر'),
        'الحفظ 06: ' + format_count(total + 6, 'بطاقة'),
        'تم 07: ' + format_count(total + 7, 'سطر'),
        'الترتيب 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_018(entries=None):
    """تقرير حتمي 018 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'سطر'),
        'الفرز 01: ' + format_count(total + 1, 'مهمة'),
        'الفرز 02: ' + format_count(total + 2, 'بطاقة'),
        'تم 03: ' + format_count(total + 3, 'أمر'),
        'المسح 04: ' + format_count(total + 4, 'ملف'),
        'التفاصيل 05: ' + format_count(total + 5, 'تنبيه'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_019(entries=None):
    """تقرير حتمي 019 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'مهمة'),
        'الحفظ 01: ' + format_count(total + 1, 'أمر'),
        'التفاصيل 02: ' + format_count(total + 2, 'دقيقة'),
        'العرض 03: ' + format_count(total + 3, 'ملف'),
        'التفاصيل 04: ' + format_count(total + 4, 'بطاقة'),
        'أقل 05: ' + format_count(total + 5, 'دقيقة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_020(entries=None):
    """تقرير حتمي 020 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'دقيقة'),
        'التفاصيل 01: ' + format_count(total + 1, 'رسالة'),
        'التأكيد 02: ' + format_count(total + 2, 'مهمة'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'بطاقة'),
        'البحث 04: ' + format_count(total + 4, 'أمر'),
        'التصفية 05: ' + format_count(total + 5, 'ملف'),
        'الطي 06: ' + format_count(total + 6, 'رسالة'),
        'الحالة 07: ' + format_count(total + 7, 'مهمة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_021(entries=None):
    """تقرير حتمي 021 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'ملف'),
        'التصفية 01: ' + format_count(total + 1, 'سطر'),
        'الإخفاء 02: ' + format_count(total + 2, 'أمر'),
        'المزيد 03: ' + format_count(total + 3, 'تنبيه'),
        'العرض 04: ' + format_count(total + 4, 'مهمة'),
        'الفرز 05: ' + format_count(total + 5, 'ملف'),
        'الفرز 06: ' + format_count(total + 6, 'بطاقة'),
        'التصفية 07: ' + format_count(total + 7, 'تنبيه'),
        'جارٍ التنفيذ 08: ' + format_count(total + 8, 'سطر'),
        'الطي 09: ' + format_count(total + 9, 'بطاقة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_022(entries=None):
    """تقرير حتمي 022 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'تنبيه'),
        'الحفظ 01: ' + format_count(total + 1, 'بطاقة'),
        'الطي 02: ' + format_count(total + 2, 'تنبيه'),
        'الإخفاء 03: ' + format_count(total + 3, 'بطاقة'),
        'التأكيد 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_023(entries=None):
    """تقرير حتمي 023 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'دقيقة'),
        'التفاصيل 01: ' + format_count(total + 1, 'تنبيه'),
        'التوسيع 02: ' + format_count(total + 2, 'تنبيه'),
        'أقل 03: ' + format_count(total + 3, 'أمر'),
        'الحفظ 04: ' + format_count(total + 4, 'بطاقة'),
        'الطي 05: ' + format_count(total + 5, 'أمر'),
        'الحفظ 06: ' + format_count(total + 6, 'تنبيه'),
        'التحديث 07: ' + format_count(total + 7, 'رسالة'),
        'الاسترجاع 08: ' + format_count(total + 8, 'تنبيه'),
        'العرض 09: ' + format_count(total + 9, 'مهمة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_024(entries=None):
    """تقرير حتمي 024 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'رسالة'),
        'التأكيد 01: ' + format_count(total + 1, 'دقيقة'),
        'أقل 02: ' + format_count(total + 2, 'تنبيه'),
        'العرض 03: ' + format_count(total + 3, 'تنبيه'),
        'الحالة 04: ' + format_count(total + 4, 'أمر'),
        'التفاصيل 05: ' + format_count(total + 5, 'بطاقة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_025(entries=None):
    """تقرير حتمي 025 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'بطاقة'),
        'الإخفاء 01: ' + format_count(total + 1, 'تنبيه'),
        'التفاصيل 02: ' + format_count(total + 2, 'بطاقة'),
        'التفاصيل 03: ' + format_count(total + 3, 'ملف'),
        'الطي 04: ' + format_count(total + 4, 'سطر'),
        'الحفظ 05: ' + format_count(total + 5, 'تنبيه'),
        'المزيد 06: ' + format_count(total + 6, 'أمر'),
        'التأكيد 07: ' + format_count(total + 7, 'تنبيه'),
        'فشل 08: ' + format_count(total + 8, 'أمر'),
        'الحالة 09: ' + format_count(total + 9, 'تنبيه'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_026(entries=None):
    """تقرير حتمي 026 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'رسالة'),
        'الملخص 01: ' + format_count(total + 1, 'مهمة'),
        'المسح 02: ' + format_count(total + 2, 'ملف'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'ملف'),
        'الإجراء 04: ' + format_count(total + 4, 'بطاقة'),
        'الترتيب 05: ' + format_count(total + 5, 'بطاقة'),
        'المزيد 06: ' + format_count(total + 6, 'بطاقة'),
        'التأكيد 07: ' + format_count(total + 7, 'أمر'),
        'الترتيب 08: ' + format_count(total + 8, 'رسالة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_delegates_027(entries=None):
    """تقرير حتمي 027 لمساحة الجداول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'بطاقة'),
        'أقل 01: ' + format_count(total + 1, 'ملف'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'رسالة'),
        'التأكيد 03: ' + format_count(total + 3, 'بطاقة'),
        'الحفظ 04: ' + format_count(total + 4, 'مهمة'),
        'التفاصيل 05: ' + format_count(total + 5, 'بطاقة'),
        'التوسيع 06: ' + format_count(total + 6, 'ملف'),
        'أقل 07: ' + format_count(total + 7, 'مهمة'),
        'المسح 08: ' + format_count(total + 8, 'تنبيه'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'TablesDelegates00Card', 'TablesDelegates01Card', 'TablesDelegates02Card', '_report_delegates_001', '_report_delegates_002', '_report_delegates_003', '_report_delegates_004', '_report_delegates_005', '_report_delegates_006', '_report_delegates_007', '_report_delegates_008', '_report_delegates_009', '_report_delegates_010', '_report_delegates_011', '_report_delegates_012', '_report_delegates_013', '_report_delegates_014', '_report_delegates_015', '_report_delegates_016', '_report_delegates_017', '_report_delegates_018', '_report_delegates_019', '_report_delegates_020', '_report_delegates_021', '_report_delegates_022', '_report_delegates_023', '_report_delegates_024', '_report_delegates_025', '_report_delegates_026', '_report_delegates_027']
