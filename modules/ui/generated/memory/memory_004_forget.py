# -*- coding: utf-8 -*-
"""مكونات واجهة الذاكرة — حزمة forget رقم 04.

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
DEFAULTS = {'التصفية': 10, 'الملخص': 92, 'التفاصيل': 27, 'بانتظار_المراجعة': 1, 'المسح': 71, 'الإجراء': 21}
LABELS = {'action': 'المزيد', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'مهمة'}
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


class MemoryForget00Card(QFrame):
    """بطاقة الذاكرة — forget، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الذاكرة · forget 04 · الترتيب'):
        super().__init__(parent)
        self.setObjectName('luna_gen_memory_forget_04_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'forget'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_memory_forget_04_00_header')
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


class MemoryForget01Card(QFrame):
    """بطاقة الذاكرة — forget، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الذاكرة · forget 04 · العرض'):
        super().__init__(parent)
        self.setObjectName('luna_gen_memory_forget_04_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'forget'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_memory_forget_04_01_header')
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


class MemoryForget02Card(QFrame):
    """بطاقة الذاكرة — forget، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الذاكرة · forget 04 · التفاصيل'):
        super().__init__(parent)
        self.setObjectName('luna_gen_memory_forget_04_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'forget'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_memory_forget_04_02_header')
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



def _report_forget_001(entries=None):
    """تقرير حتمي 001 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'أمر'),
        'الاسترجاع 01: ' + format_count(total + 1, 'بطاقة'),
        'الإخفاء 02: ' + format_count(total + 2, 'دقيقة'),
        'فشل 03: ' + format_count(total + 3, 'ملف'),
        'تم 04: ' + format_count(total + 4, 'دقيقة'),
        'الحالة 05: ' + format_count(total + 5, 'دقيقة'),
        'التصفية 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_002(entries=None):
    """تقرير حتمي 002 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'دقيقة'),
        'العرض 01: ' + format_count(total + 1, 'أمر'),
        'الترتيب 02: ' + format_count(total + 2, 'رسالة'),
        'الفرز 03: ' + format_count(total + 3, 'سطر'),
        'الحالة 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_003(entries=None):
    """تقرير حتمي 003 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'رسالة'),
        'فشل 01: ' + format_count(total + 1, 'تنبيه'),
        'الملخص 02: ' + format_count(total + 2, 'ملف'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'ملف'),
        'العرض 04: ' + format_count(total + 4, 'تنبيه'),
        'العرض 05: ' + format_count(total + 5, 'بطاقة'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'رسالة'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'أمر'),
        'التصفية 08: ' + format_count(total + 8, 'ملف'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_004(entries=None):
    """تقرير حتمي 004 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'مهمة'),
        'التصفية 01: ' + format_count(total + 1, 'رسالة'),
        'أقل 02: ' + format_count(total + 2, 'مهمة'),
        'الحفظ 03: ' + format_count(total + 3, 'تنبيه'),
        'الفرز 04: ' + format_count(total + 4, 'مهمة'),
        'الحالة 05: ' + format_count(total + 5, 'أمر'),
        'البحث 06: ' + format_count(total + 6, 'سطر'),
        'التوسيع 07: ' + format_count(total + 7, 'أمر'),
        'الحالة 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_005(entries=None):
    """تقرير حتمي 005 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'دقيقة'),
        'الحفظ 01: ' + format_count(total + 1, 'تنبيه'),
        'الحفظ 02: ' + format_count(total + 2, 'رسالة'),
        'التصفية 03: ' + format_count(total + 3, 'ملف'),
        'المسح 04: ' + format_count(total + 4, 'سطر'),
        'التحديث 05: ' + format_count(total + 5, 'مهمة'),
        'التصفية 06: ' + format_count(total + 6, 'بطاقة'),
        'الحفظ 07: ' + format_count(total + 7, 'سطر'),
        'الطي 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_006(entries=None):
    """تقرير حتمي 006 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'مهمة'),
        'الترتيب 01: ' + format_count(total + 1, 'رسالة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'مهمة'),
        'الفرز 03: ' + format_count(total + 3, 'رسالة'),
        'الإخفاء 04: ' + format_count(total + 4, 'أمر'),
        'المسح 05: ' + format_count(total + 5, 'أمر'),
        'الحالة 06: ' + format_count(total + 6, 'سطر'),
        'الإجراء 07: ' + format_count(total + 7, 'دقيقة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_007(entries=None):
    """تقرير حتمي 007 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'رسالة'),
        'المسح 01: ' + format_count(total + 1, 'بطاقة'),
        'التصفية 02: ' + format_count(total + 2, 'بطاقة'),
        'المزيد 03: ' + format_count(total + 3, 'سطر'),
        'تم 04: ' + format_count(total + 4, 'سطر'),
        'الإخفاء 05: ' + format_count(total + 5, 'سطر'),
        'الحفظ 06: ' + format_count(total + 6, 'أمر'),
        'المزيد 07: ' + format_count(total + 7, 'دقيقة'),
        'التراجع 08: ' + format_count(total + 8, 'سطر'),
        'الفرز 09: ' + format_count(total + 9, 'ملف'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_008(entries=None):
    """تقرير حتمي 008 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'دقيقة'),
        'الطي 01: ' + format_count(total + 1, 'تنبيه'),
        'التفاصيل 02: ' + format_count(total + 2, 'بطاقة'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'مهمة'),
        'المسح 04: ' + format_count(total + 4, 'دقيقة'),
        'التصفية 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_009(entries=None):
    """تقرير حتمي 009 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'تنبيه'),
        'أقل 01: ' + format_count(total + 1, 'رسالة'),
        'المسح 02: ' + format_count(total + 2, 'سطر'),
        'الاسترجاع 03: ' + format_count(total + 3, 'تنبيه'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_010(entries=None):
    """تقرير حتمي 010 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'بطاقة'),
        'التأكيد 01: ' + format_count(total + 1, 'مهمة'),
        'التحديث 02: ' + format_count(total + 2, 'بطاقة'),
        'التصفية 03: ' + format_count(total + 3, 'رسالة'),
        'فشل 04: ' + format_count(total + 4, 'سطر'),
        'البحث 05: ' + format_count(total + 5, 'مهمة'),
        'المسح 06: ' + format_count(total + 6, 'سطر'),
        'التأكيد 07: ' + format_count(total + 7, 'سطر'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_011(entries=None):
    """تقرير حتمي 011 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'أمر'),
        'الملخص 01: ' + format_count(total + 1, 'بطاقة'),
        'الحالة 02: ' + format_count(total + 2, 'أمر'),
        'المسح 03: ' + format_count(total + 3, 'تنبيه'),
        'التصفية 04: ' + format_count(total + 4, 'مهمة'),
        'فشل 05: ' + format_count(total + 5, 'مهمة'),
        'التفاصيل 06: ' + format_count(total + 6, 'رسالة'),
        'فشل 07: ' + format_count(total + 7, 'بطاقة'),
        'المسح 08: ' + format_count(total + 8, 'رسالة'),
        'البحث 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_012(entries=None):
    """تقرير حتمي 012 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'سطر'),
        'المزيد 01: ' + format_count(total + 1, 'بطاقة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'سطر'),
        'البحث 03: ' + format_count(total + 3, 'سطر'),
        'الفرز 04: ' + format_count(total + 4, 'مهمة'),
        'المسح 05: ' + format_count(total + 5, 'رسالة'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'دقيقة'),
        'الحفظ 07: ' + format_count(total + 7, 'بطاقة'),
        'الفرز 08: ' + format_count(total + 8, 'تنبيه'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_013(entries=None):
    """تقرير حتمي 013 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'ملف'),
        'الطي 01: ' + format_count(total + 1, 'أمر'),
        'المسح 02: ' + format_count(total + 2, 'بطاقة'),
        'التأكيد 03: ' + format_count(total + 3, 'بطاقة'),
        'أقل 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_014(entries=None):
    """تقرير حتمي 014 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'دقيقة'),
        'الحالة 01: ' + format_count(total + 1, 'ملف'),
        'التصفية 02: ' + format_count(total + 2, 'سطر'),
        'التراجع 03: ' + format_count(total + 3, 'دقيقة'),
        'التوسيع 04: ' + format_count(total + 4, 'دقيقة'),
        'أقل 05: ' + format_count(total + 5, 'رسالة'),
        'البحث 06: ' + format_count(total + 6, 'دقيقة'),
        'المسح 07: ' + format_count(total + 7, 'تنبيه'),
        'التصفية 08: ' + format_count(total + 8, 'بطاقة'),
        'المسح 09: ' + format_count(total + 9, 'رسالة'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_015(entries=None):
    """تقرير حتمي 015 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'سطر'),
        'الفرز 01: ' + format_count(total + 1, 'تنبيه'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'ملف'),
        'التفاصيل 03: ' + format_count(total + 3, 'سطر'),
        'الحالة 04: ' + format_count(total + 4, 'رسالة'),
        'التأكيد 05: ' + format_count(total + 5, 'بطاقة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_016(entries=None):
    """تقرير حتمي 016 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'ملف'),
        'التوسيع 01: ' + format_count(total + 1, 'دقيقة'),
        'الحالة 02: ' + format_count(total + 2, 'مهمة'),
        'الحفظ 03: ' + format_count(total + 3, 'بطاقة'),
        'الطي 04: ' + format_count(total + 4, 'رسالة'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'مهمة'),
        'الإخفاء 06: ' + format_count(total + 6, 'ملف'),
        'المزيد 07: ' + format_count(total + 7, 'سطر'),
        'التفاصيل 08: ' + format_count(total + 8, 'رسالة'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_017(entries=None):
    """تقرير حتمي 017 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'سطر'),
        'أقل 01: ' + format_count(total + 1, 'دقيقة'),
        'التحديث 02: ' + format_count(total + 2, 'سطر'),
        'التراجع 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_018(entries=None):
    """تقرير حتمي 018 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'بطاقة'),
        'الترتيب 01: ' + format_count(total + 1, 'أمر'),
        'التأكيد 02: ' + format_count(total + 2, 'بطاقة'),
        'أقل 03: ' + format_count(total + 3, 'ملف'),
        'الفرز 04: ' + format_count(total + 4, 'أمر'),
        'الترتيب 05: ' + format_count(total + 5, 'بطاقة'),
        'الحالة 06: ' + format_count(total + 6, 'رسالة'),
        'المزيد 07: ' + format_count(total + 7, 'سطر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_019(entries=None):
    """تقرير حتمي 019 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'مهمة'),
        'تم 01: ' + format_count(total + 1, 'دقيقة'),
        'تم 02: ' + format_count(total + 2, 'بطاقة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'رسالة'),
        'الحالة 04: ' + format_count(total + 4, 'بطاقة'),
        'الملخص 05: ' + format_count(total + 5, 'تنبيه'),
        'العرض 06: ' + format_count(total + 6, 'تنبيه'),
        'الإخفاء 07: ' + format_count(total + 7, 'مهمة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_020(entries=None):
    """تقرير حتمي 020 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'تنبيه'),
        'التصفية 01: ' + format_count(total + 1, 'دقيقة'),
        'التفاصيل 02: ' + format_count(total + 2, 'سطر'),
        'الحفظ 03: ' + format_count(total + 3, 'تنبيه'),
        'المزيد 04: ' + format_count(total + 4, 'مهمة'),
        'الفرز 05: ' + format_count(total + 5, 'أمر'),
        'التأكيد 06: ' + format_count(total + 6, 'سطر'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_021(entries=None):
    """تقرير حتمي 021 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'دقيقة'),
        'الحالة 01: ' + format_count(total + 1, 'رسالة'),
        'التفاصيل 02: ' + format_count(total + 2, 'ملف'),
        'الاسترجاع 03: ' + format_count(total + 3, 'ملف'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_022(entries=None):
    """تقرير حتمي 022 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'أمر'),
        'الإخفاء 01: ' + format_count(total + 1, 'بطاقة'),
        'الإخفاء 02: ' + format_count(total + 2, 'تنبيه'),
        'الطي 03: ' + format_count(total + 3, 'تنبيه'),
        'الاسترجاع 04: ' + format_count(total + 4, 'رسالة'),
        'الإجراء 05: ' + format_count(total + 5, 'أمر'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_023(entries=None):
    """تقرير حتمي 023 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'مهمة'),
        'التحديث 01: ' + format_count(total + 1, 'ملف'),
        'الإجراء 02: ' + format_count(total + 2, 'أمر'),
        'التوسيع 03: ' + format_count(total + 3, 'أمر'),
        'الإخفاء 04: ' + format_count(total + 4, 'ملف'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'تنبيه'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_024(entries=None):
    """تقرير حتمي 024 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'بطاقة'),
        'التوسيع 01: ' + format_count(total + 1, 'تنبيه'),
        'التفاصيل 02: ' + format_count(total + 2, 'دقيقة'),
        'تم 03: ' + format_count(total + 3, 'دقيقة'),
        'المسح 04: ' + format_count(total + 4, 'ملف'),
        'الإخفاء 05: ' + format_count(total + 5, 'مهمة'),
        'التراجع 06: ' + format_count(total + 6, 'ملف'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'رسالة'),
        'البحث 08: ' + format_count(total + 8, 'ملف'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_025(entries=None):
    """تقرير حتمي 025 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'دقيقة'),
        'فشل 01: ' + format_count(total + 1, 'سطر'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'أمر'),
        'الحفظ 03: ' + format_count(total + 3, 'رسالة'),
        'التصفية 04: ' + format_count(total + 4, 'سطر'),
        'التفاصيل 05: ' + format_count(total + 5, 'مهمة'),
        'المزيد 06: ' + format_count(total + 6, 'أمر'),
        'التفاصيل 07: ' + format_count(total + 7, 'ملف'),
        'تم 08: ' + format_count(total + 8, 'رسالة'),
        'أقل 09: ' + format_count(total + 9, 'ملف'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_026(entries=None):
    """تقرير حتمي 026 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'تنبيه'),
        'البحث 01: ' + format_count(total + 1, 'أمر'),
        'الحفظ 02: ' + format_count(total + 2, 'سطر'),
        'الاسترجاع 03: ' + format_count(total + 3, 'مهمة'),
        'أقل 04: ' + format_count(total + 4, 'تنبيه'),
        'الاسترجاع 05: ' + format_count(total + 5, 'تنبيه'),
        'أقل 06: ' + format_count(total + 6, 'أمر'),
        'التصفية 07: ' + format_count(total + 7, 'رسالة'),
        'العرض 08: ' + format_count(total + 8, 'تنبيه'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_forget_027(entries=None):
    """تقرير حتمي 027 لمساحة الذاكرة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'ملف'),
        'الترتيب 01: ' + format_count(total + 1, 'دقيقة'),
        'العرض 02: ' + format_count(total + 2, 'دقيقة'),
        'الاسترجاع 03: ' + format_count(total + 3, 'تنبيه'),
        'الملخص 04: ' + format_count(total + 4, 'سطر'),
        'الحفظ 05: ' + format_count(total + 5, 'سطر'),
        'الملخص 06: ' + format_count(total + 6, 'مهمة'),
        'التصفية 07: ' + format_count(total + 7, 'مهمة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'MemoryForget00Card', 'MemoryForget01Card', 'MemoryForget02Card', '_report_forget_001', '_report_forget_002', '_report_forget_003', '_report_forget_004', '_report_forget_005', '_report_forget_006', '_report_forget_007', '_report_forget_008', '_report_forget_009', '_report_forget_010', '_report_forget_011', '_report_forget_012', '_report_forget_013', '_report_forget_014', '_report_forget_015', '_report_forget_016', '_report_forget_017', '_report_forget_018', '_report_forget_019', '_report_forget_020', '_report_forget_021', '_report_forget_022', '_report_forget_023', '_report_forget_024', '_report_forget_025', '_report_forget_026', '_report_forget_027']
