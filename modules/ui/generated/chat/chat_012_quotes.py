# -*- coding: utf-8 -*-
"""مكونات واجهة المحادثة — حزمة quotes رقم 12.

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
DEFAULTS = {'الإجراء': 85, 'بانتظار_المراجعة': 63, 'الحفظ': 41, 'التوسيع': 78}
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


class ChatQuotes00Card(QFrame):
    """بطاقة المحادثة — quotes، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='المحادثة · quotes 12 · العرض'):
        super().__init__(parent)
        self.setObjectName('luna_gen_chat_quotes_12_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'quotes'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_chat_quotes_12_00_header')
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


class ChatQuotes01Card(QFrame):
    """بطاقة المحادثة — quotes، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='المحادثة · quotes 12 · الفرز'):
        super().__init__(parent)
        self.setObjectName('luna_gen_chat_quotes_12_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'quotes'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_chat_quotes_12_01_header')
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


class ChatQuotes02Card(QFrame):
    """بطاقة المحادثة — quotes، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='المحادثة · quotes 12 · المزيد'):
        super().__init__(parent)
        self.setObjectName('luna_gen_chat_quotes_12_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'quotes'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_chat_quotes_12_02_header')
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



def _report_quotes_001(entries=None):
    """تقرير حتمي 001 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'سطر'),
        'الإجراء 01: ' + format_count(total + 1, 'تنبيه'),
        'الملخص 02: ' + format_count(total + 2, 'بطاقة'),
        'التأكيد 03: ' + format_count(total + 3, 'دقيقة'),
        'التصفية 04: ' + format_count(total + 4, 'تنبيه'),
        'الاسترجاع 05: ' + format_count(total + 5, 'أمر'),
        'التراجع 06: ' + format_count(total + 6, 'رسالة'),
        'المسح 07: ' + format_count(total + 7, 'دقيقة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_002(entries=None):
    """تقرير حتمي 002 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'سطر'),
        'تم 01: ' + format_count(total + 1, 'تنبيه'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'ملف'),
        'التحديث 03: ' + format_count(total + 3, 'ملف'),
        'الملخص 04: ' + format_count(total + 4, 'تنبيه'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_003(entries=None):
    """تقرير حتمي 003 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'تنبيه'),
        'الاسترجاع 01: ' + format_count(total + 1, 'بطاقة'),
        'التأكيد 02: ' + format_count(total + 2, 'ملف'),
        'العرض 03: ' + format_count(total + 3, 'بطاقة'),
        'الإجراء 04: ' + format_count(total + 4, 'سطر'),
        'الحالة 05: ' + format_count(total + 5, 'ملف'),
        'البحث 06: ' + format_count(total + 6, 'سطر'),
        'التوسيع 07: ' + format_count(total + 7, 'سطر'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_004(entries=None):
    """تقرير حتمي 004 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'رسالة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'رسالة'),
        'الإخفاء 02: ' + format_count(total + 2, 'تنبيه'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'ملف'),
        'التوسيع 04: ' + format_count(total + 4, 'سطر'),
        'التحديث 05: ' + format_count(total + 5, 'ملف'),
        'الطي 06: ' + format_count(total + 6, 'بطاقة'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_005(entries=None):
    """تقرير حتمي 005 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'ملف'),
        'الحفظ 01: ' + format_count(total + 1, 'بطاقة'),
        'المسح 02: ' + format_count(total + 2, 'مهمة'),
        'التأكيد 03: ' + format_count(total + 3, 'تنبيه'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'ملف'),
        'الطي 05: ' + format_count(total + 5, 'مهمة'),
        'التحديث 06: ' + format_count(total + 6, 'سطر'),
        'التحديث 07: ' + format_count(total + 7, 'سطر'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_006(entries=None):
    """تقرير حتمي 006 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'ملف'),
        'التوسيع 01: ' + format_count(total + 1, 'رسالة'),
        'التراجع 02: ' + format_count(total + 2, 'تنبيه'),
        'الإجراء 03: ' + format_count(total + 3, 'بطاقة'),
        'التفاصيل 04: ' + format_count(total + 4, 'دقيقة'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_007(entries=None):
    """تقرير حتمي 007 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'تنبيه'),
        'فشل 01: ' + format_count(total + 1, 'رسالة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'دقيقة'),
        'الترتيب 03: ' + format_count(total + 3, 'رسالة'),
        'المسح 04: ' + format_count(total + 4, 'دقيقة'),
        'الترتيب 05: ' + format_count(total + 5, 'دقيقة'),
        'الإجراء 06: ' + format_count(total + 6, 'بطاقة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_008(entries=None):
    """تقرير حتمي 008 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'مهمة'),
        'التراجع 01: ' + format_count(total + 1, 'بطاقة'),
        'التصفية 02: ' + format_count(total + 2, 'مهمة'),
        'المسح 03: ' + format_count(total + 3, 'مهمة'),
        'الإخفاء 04: ' + format_count(total + 4, 'تنبيه'),
        'التراجع 05: ' + format_count(total + 5, 'مهمة'),
        'الترتيب 06: ' + format_count(total + 6, 'سطر'),
        'المزيد 07: ' + format_count(total + 7, 'رسالة'),
        'التأكيد 08: ' + format_count(total + 8, 'أمر'),
        'التوسيع 09: ' + format_count(total + 9, 'دقيقة'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_009(entries=None):
    """تقرير حتمي 009 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'سطر'),
        'الحفظ 01: ' + format_count(total + 1, 'بطاقة'),
        'الإجراء 02: ' + format_count(total + 2, 'سطر'),
        'التحديث 03: ' + format_count(total + 3, 'رسالة'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'سطر'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_010(entries=None):
    """تقرير حتمي 010 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'أمر'),
        'المسح 01: ' + format_count(total + 1, 'دقيقة'),
        'الترتيب 02: ' + format_count(total + 2, 'بطاقة'),
        'التأكيد 03: ' + format_count(total + 3, 'ملف'),
        'فشل 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_011(entries=None):
    """تقرير حتمي 011 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'تنبيه'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'بطاقة'),
        'المزيد 02: ' + format_count(total + 2, 'مهمة'),
        'التراجع 03: ' + format_count(total + 3, 'مهمة'),
        'الحالة 04: ' + format_count(total + 4, 'ملف'),
        'فشل 05: ' + format_count(total + 5, 'مهمة'),
        'الاسترجاع 06: ' + format_count(total + 6, 'أمر'),
        'فشل 07: ' + format_count(total + 7, 'أمر'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_012(entries=None):
    """تقرير حتمي 012 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'ملف'),
        'التحديث 01: ' + format_count(total + 1, 'ملف'),
        'الفرز 02: ' + format_count(total + 2, 'ملف'),
        'الحفظ 03: ' + format_count(total + 3, 'رسالة'),
        'العرض 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_013(entries=None):
    """تقرير حتمي 013 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'ملف'),
        'الترتيب 01: ' + format_count(total + 1, 'تنبيه'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'مهمة'),
        'الإجراء 03: ' + format_count(total + 3, 'بطاقة'),
        'أقل 04: ' + format_count(total + 4, 'رسالة'),
        'فشل 05: ' + format_count(total + 5, 'تنبيه'),
        'الاسترجاع 06: ' + format_count(total + 6, 'سطر'),
        'الإجراء 07: ' + format_count(total + 7, 'سطر'),
        'الإجراء 08: ' + format_count(total + 8, 'بطاقة'),
        'التراجع 09: ' + format_count(total + 9, 'رسالة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_014(entries=None):
    """تقرير حتمي 014 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'أمر'),
        'الطي 01: ' + format_count(total + 1, 'دقيقة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'رسالة'),
        'المسح 03: ' + format_count(total + 3, 'أمر'),
        'فشل 04: ' + format_count(total + 4, 'أمر'),
        'الملخص 05: ' + format_count(total + 5, 'أمر'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_015(entries=None):
    """تقرير حتمي 015 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'مهمة'),
        'التأكيد 01: ' + format_count(total + 1, 'دقيقة'),
        'التفاصيل 02: ' + format_count(total + 2, 'مهمة'),
        'الاسترجاع 03: ' + format_count(total + 3, 'تنبيه'),
        'تم 04: ' + format_count(total + 4, 'ملف'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'سطر'),
        'الترتيب 06: ' + format_count(total + 6, 'دقيقة'),
        'المسح 07: ' + format_count(total + 7, 'دقيقة'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_016(entries=None):
    """تقرير حتمي 016 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'أمر'),
        'الإخفاء 01: ' + format_count(total + 1, 'ملف'),
        'فشل 02: ' + format_count(total + 2, 'رسالة'),
        'التحديث 03: ' + format_count(total + 3, 'دقيقة'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'ملف'),
        'الملخص 05: ' + format_count(total + 5, 'سطر'),
        'الحفظ 06: ' + format_count(total + 6, 'دقيقة'),
        'التحديث 07: ' + format_count(total + 7, 'رسالة'),
        'الملخص 08: ' + format_count(total + 8, 'رسالة'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_017(entries=None):
    """تقرير حتمي 017 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'رسالة'),
        'العرض 01: ' + format_count(total + 1, 'دقيقة'),
        'البحث 02: ' + format_count(total + 2, 'سطر'),
        'الفرز 03: ' + format_count(total + 3, 'بطاقة'),
        'الفرز 04: ' + format_count(total + 4, 'تنبيه'),
        'التأكيد 05: ' + format_count(total + 5, 'تنبيه'),
        'الطي 06: ' + format_count(total + 6, 'ملف'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_018(entries=None):
    """تقرير حتمي 018 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'تنبيه'),
        'الفرز 01: ' + format_count(total + 1, 'مهمة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'تنبيه'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'مهمة'),
        'الإخفاء 04: ' + format_count(total + 4, 'بطاقة'),
        'التحديث 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_019(entries=None):
    """تقرير حتمي 019 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'دقيقة'),
        'التفاصيل 01: ' + format_count(total + 1, 'تنبيه'),
        'الحالة 02: ' + format_count(total + 2, 'رسالة'),
        'الملخص 03: ' + format_count(total + 3, 'تنبيه'),
        'التحديث 04: ' + format_count(total + 4, 'مهمة'),
        'التراجع 05: ' + format_count(total + 5, 'بطاقة'),
        'التراجع 06: ' + format_count(total + 6, 'تنبيه'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'سطر'),
        'التفاصيل 08: ' + format_count(total + 8, 'رسالة'),
        'التحديث 09: ' + format_count(total + 9, 'مهمة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_020(entries=None):
    """تقرير حتمي 020 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'رسالة'),
        'العرض 01: ' + format_count(total + 1, 'سطر'),
        'الإجراء 02: ' + format_count(total + 2, 'رسالة'),
        'فشل 03: ' + format_count(total + 3, 'دقيقة'),
        'الحفظ 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_021(entries=None):
    """تقرير حتمي 021 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'بطاقة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'مهمة'),
        'التوسيع 02: ' + format_count(total + 2, 'سطر'),
        'المزيد 03: ' + format_count(total + 3, 'أمر'),
        'التحديث 04: ' + format_count(total + 4, 'ملف'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_022(entries=None):
    """تقرير حتمي 022 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'ملف'),
        'التصفية 01: ' + format_count(total + 1, 'سطر'),
        'التصفية 02: ' + format_count(total + 2, 'ملف'),
        'الحفظ 03: ' + format_count(total + 3, 'تنبيه'),
        'الإجراء 04: ' + format_count(total + 4, 'أمر'),
        'الاسترجاع 05: ' + format_count(total + 5, 'دقيقة'),
        'التصفية 06: ' + format_count(total + 6, 'ملف'),
        'التحديث 07: ' + format_count(total + 7, 'رسالة'),
        'جارٍ التنفيذ 08: ' + format_count(total + 8, 'رسالة'),
        'التراجع 09: ' + format_count(total + 9, 'رسالة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_023(entries=None):
    """تقرير حتمي 023 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'أمر'),
        'الترتيب 01: ' + format_count(total + 1, 'تنبيه'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'ملف'),
        'الإجراء 03: ' + format_count(total + 3, 'أمر'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_024(entries=None):
    """تقرير حتمي 024 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'ملف'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'ملف'),
        'الملخص 02: ' + format_count(total + 2, 'سطر'),
        'التفاصيل 03: ' + format_count(total + 3, 'أمر'),
        'الإجراء 04: ' + format_count(total + 4, 'سطر'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'بطاقة'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_025(entries=None):
    """تقرير حتمي 025 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'ملف'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'بطاقة'),
        'الحفظ 02: ' + format_count(total + 2, 'سطر'),
        'الملخص 03: ' + format_count(total + 3, 'بطاقة'),
        'التراجع 04: ' + format_count(total + 4, 'رسالة'),
        'البحث 05: ' + format_count(total + 5, 'أمر'),
        'التأكيد 06: ' + format_count(total + 6, 'مهمة'),
        'المسح 07: ' + format_count(total + 7, 'رسالة'),
        'بانتظار المراجعة 08: ' + format_count(total + 8, 'سطر'),
        'التراجع 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_026(entries=None):
    """تقرير حتمي 026 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'دقيقة'),
        'الإخفاء 01: ' + format_count(total + 1, 'تنبيه'),
        'التصفية 02: ' + format_count(total + 2, 'أمر'),
        'البحث 03: ' + format_count(total + 3, 'سطر'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_quotes_027(entries=None):
    """تقرير حتمي 027 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'رسالة'),
        'الحالة 01: ' + format_count(total + 1, 'مهمة'),
        'التصفية 02: ' + format_count(total + 2, 'أمر'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'أمر'),
        'الإخفاء 04: ' + format_count(total + 4, 'أمر'),
        'الترتيب 05: ' + format_count(total + 5, 'تنبيه'),
        'الطي 06: ' + format_count(total + 6, 'أمر'),
        'التأكيد 07: ' + format_count(total + 7, 'سطر'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'ChatQuotes00Card', 'ChatQuotes01Card', 'ChatQuotes02Card', '_report_quotes_001', '_report_quotes_002', '_report_quotes_003', '_report_quotes_004', '_report_quotes_005', '_report_quotes_006', '_report_quotes_007', '_report_quotes_008', '_report_quotes_009', '_report_quotes_010', '_report_quotes_011', '_report_quotes_012', '_report_quotes_013', '_report_quotes_014', '_report_quotes_015', '_report_quotes_016', '_report_quotes_017', '_report_quotes_018', '_report_quotes_019', '_report_quotes_020', '_report_quotes_021', '_report_quotes_022', '_report_quotes_023', '_report_quotes_024', '_report_quotes_025', '_report_quotes_026', '_report_quotes_027']
