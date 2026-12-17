# -*- coding: utf-8 -*-
"""مكونات واجهة المحادثة — حزمة bubbles رقم 07.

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
DEFAULTS = {'الحفظ': 24, 'فشل': 98, 'البحث': 6, 'التأكيد': 76, 'جارٍ_التنفيذ': 51, 'الفرز': 93}
LABELS = {'action': 'تم', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'دقيقة'}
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


class ChatBubbles00Card(QFrame):
    """بطاقة المحادثة — bubbles، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='المحادثة · bubbles 07 · المسح'):
        super().__init__(parent)
        self.setObjectName('luna_gen_chat_bubbles_07_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'bubbles'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_chat_bubbles_07_00_header')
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


class ChatBubbles01Card(QFrame):
    """بطاقة المحادثة — bubbles، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='المحادثة · bubbles 07 · أقل'):
        super().__init__(parent)
        self.setObjectName('luna_gen_chat_bubbles_07_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'bubbles'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_chat_bubbles_07_01_header')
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


class ChatBubbles02Card(QFrame):
    """بطاقة المحادثة — bubbles، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='المحادثة · bubbles 07 · التراجع'):
        super().__init__(parent)
        self.setObjectName('luna_gen_chat_bubbles_07_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'bubbles'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_chat_bubbles_07_02_header')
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



def _report_bubbles_001(entries=None):
    """تقرير حتمي 001 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'ملف'),
        'الترتيب 01: ' + format_count(total + 1, 'بطاقة'),
        'الإجراء 02: ' + format_count(total + 2, 'رسالة'),
        'المسح 03: ' + format_count(total + 3, 'تنبيه'),
        'التصفية 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_002(entries=None):
    """تقرير حتمي 002 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'سطر'),
        'الحفظ 01: ' + format_count(total + 1, 'رسالة'),
        'التأكيد 02: ' + format_count(total + 2, 'مهمة'),
        'التراجع 03: ' + format_count(total + 3, 'رسالة'),
        'التفاصيل 04: ' + format_count(total + 4, 'ملف'),
        'الحالة 05: ' + format_count(total + 5, 'رسالة'),
        'أقل 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_003(entries=None):
    """تقرير حتمي 003 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'دقيقة'),
        'التوسيع 01: ' + format_count(total + 1, 'سطر'),
        'الإجراء 02: ' + format_count(total + 2, 'ملف'),
        'التصفية 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_004(entries=None):
    """تقرير حتمي 004 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'سطر'),
        'أقل 01: ' + format_count(total + 1, 'دقيقة'),
        'الترتيب 02: ' + format_count(total + 2, 'دقيقة'),
        'التأكيد 03: ' + format_count(total + 3, 'رسالة'),
        'التأكيد 04: ' + format_count(total + 4, 'أمر'),
        'البحث 05: ' + format_count(total + 5, 'تنبيه'),
        'التأكيد 06: ' + format_count(total + 6, 'ملف'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_005(entries=None):
    """تقرير حتمي 005 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'سطر'),
        'التراجع 01: ' + format_count(total + 1, 'ملف'),
        'التوسيع 02: ' + format_count(total + 2, 'مهمة'),
        'المسح 03: ' + format_count(total + 3, 'أمر'),
        'الاسترجاع 04: ' + format_count(total + 4, 'سطر'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'تنبيه'),
        'الاسترجاع 06: ' + format_count(total + 6, 'تنبيه'),
        'الملخص 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_006(entries=None):
    """تقرير حتمي 006 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'تنبيه'),
        'التصفية 01: ' + format_count(total + 1, 'مهمة'),
        'التصفية 02: ' + format_count(total + 2, 'بطاقة'),
        'تم 03: ' + format_count(total + 3, 'تنبيه'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_007(entries=None):
    """تقرير حتمي 007 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'مهمة'),
        'المسح 01: ' + format_count(total + 1, 'سطر'),
        'فشل 02: ' + format_count(total + 2, 'بطاقة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'سطر'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_008(entries=None):
    """تقرير حتمي 008 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'سطر'),
        'الترتيب 01: ' + format_count(total + 1, 'مهمة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'رسالة'),
        'البحث 03: ' + format_count(total + 3, 'أمر'),
        'الطي 04: ' + format_count(total + 4, 'ملف'),
        'التحديث 05: ' + format_count(total + 5, 'ملف'),
        'الترتيب 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_009(entries=None):
    """تقرير حتمي 009 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'أمر'),
        'العرض 01: ' + format_count(total + 1, 'مهمة'),
        'الملخص 02: ' + format_count(total + 2, 'رسالة'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'مهمة'),
        'التفاصيل 04: ' + format_count(total + 4, 'سطر'),
        'التحديث 05: ' + format_count(total + 5, 'أمر'),
        'الحفظ 06: ' + format_count(total + 6, 'تنبيه'),
        'التصفية 07: ' + format_count(total + 7, 'ملف'),
        'الإجراء 08: ' + format_count(total + 8, 'مهمة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_010(entries=None):
    """تقرير حتمي 010 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'رسالة'),
        'الملخص 01: ' + format_count(total + 1, 'سطر'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'أمر'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'بطاقة'),
        'الحالة 04: ' + format_count(total + 4, 'سطر'),
        'الاسترجاع 05: ' + format_count(total + 5, 'مهمة'),
        'الطي 06: ' + format_count(total + 6, 'مهمة'),
        'الترتيب 07: ' + format_count(total + 7, 'مهمة'),
        'الإخفاء 08: ' + format_count(total + 8, 'مهمة'),
        'جارٍ التنفيذ 09: ' + format_count(total + 9, 'تنبيه'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_011(entries=None):
    """تقرير حتمي 011 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'سطر'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'سطر'),
        'الإخفاء 02: ' + format_count(total + 2, 'رسالة'),
        'التفاصيل 03: ' + format_count(total + 3, 'رسالة'),
        'التوسيع 04: ' + format_count(total + 4, 'مهمة'),
        'التوسيع 05: ' + format_count(total + 5, 'أمر'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_012(entries=None):
    """تقرير حتمي 012 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'ملف'),
        'العرض 01: ' + format_count(total + 1, 'ملف'),
        'العرض 02: ' + format_count(total + 2, 'بطاقة'),
        'الحفظ 03: ' + format_count(total + 3, 'رسالة'),
        'الطي 04: ' + format_count(total + 4, 'تنبيه'),
        'التفاصيل 05: ' + format_count(total + 5, 'سطر'),
        'الترتيب 06: ' + format_count(total + 6, 'ملف'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_013(entries=None):
    """تقرير حتمي 013 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'رسالة'),
        'البحث 01: ' + format_count(total + 1, 'ملف'),
        'المسح 02: ' + format_count(total + 2, 'أمر'),
        'الحفظ 03: ' + format_count(total + 3, 'أمر'),
        'التأكيد 04: ' + format_count(total + 4, 'بطاقة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_014(entries=None):
    """تقرير حتمي 014 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'سطر'),
        'الفرز 01: ' + format_count(total + 1, 'تنبيه'),
        'التراجع 02: ' + format_count(total + 2, 'رسالة'),
        'الإجراء 03: ' + format_count(total + 3, 'رسالة'),
        'التراجع 04: ' + format_count(total + 4, 'أمر'),
        'الحالة 05: ' + format_count(total + 5, 'دقيقة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_015(entries=None):
    """تقرير حتمي 015 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'تنبيه'),
        'الحفظ 01: ' + format_count(total + 1, 'بطاقة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'مهمة'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'سطر'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'دقيقة'),
        'الطي 05: ' + format_count(total + 5, 'دقيقة'),
        'المسح 06: ' + format_count(total + 6, 'بطاقة'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'رسالة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_016(entries=None):
    """تقرير حتمي 016 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'دقيقة'),
        'الاسترجاع 01: ' + format_count(total + 1, 'رسالة'),
        'الإجراء 02: ' + format_count(total + 2, 'بطاقة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'ملف'),
        'العرض 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_017(entries=None):
    """تقرير حتمي 017 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'تنبيه'),
        'أقل 01: ' + format_count(total + 1, 'أمر'),
        'الحالة 02: ' + format_count(total + 2, 'تنبيه'),
        'الملخص 03: ' + format_count(total + 3, 'أمر'),
        'البحث 04: ' + format_count(total + 4, 'ملف'),
        'تم 05: ' + format_count(total + 5, 'رسالة'),
        'الإخفاء 06: ' + format_count(total + 6, 'تنبيه'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_018(entries=None):
    """تقرير حتمي 018 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'دقيقة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'مهمة'),
        'الفرز 02: ' + format_count(total + 2, 'ملف'),
        'تم 03: ' + format_count(total + 3, 'أمر'),
        'العرض 04: ' + format_count(total + 4, 'دقيقة'),
        'الحفظ 05: ' + format_count(total + 5, 'سطر'),
        'الطي 06: ' + format_count(total + 6, 'ملف'),
        'البحث 07: ' + format_count(total + 7, 'دقيقة'),
        'فشل 08: ' + format_count(total + 8, 'رسالة'),
        'الإجراء 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_019(entries=None):
    """تقرير حتمي 019 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'ملف'),
        'الطي 01: ' + format_count(total + 1, 'بطاقة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'تنبيه'),
        'الإجراء 03: ' + format_count(total + 3, 'بطاقة'),
        'العرض 04: ' + format_count(total + 4, 'بطاقة'),
        'الحالة 05: ' + format_count(total + 5, 'بطاقة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_020(entries=None):
    """تقرير حتمي 020 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'تنبيه'),
        'الحفظ 01: ' + format_count(total + 1, 'دقيقة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'بطاقة'),
        'العرض 03: ' + format_count(total + 3, 'مهمة'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_021(entries=None):
    """تقرير حتمي 021 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'رسالة'),
        'الحفظ 01: ' + format_count(total + 1, 'رسالة'),
        'العرض 02: ' + format_count(total + 2, 'تنبيه'),
        'الإجراء 03: ' + format_count(total + 3, 'أمر'),
        'الحالة 04: ' + format_count(total + 4, 'تنبيه'),
        'الفرز 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_022(entries=None):
    """تقرير حتمي 022 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'بطاقة'),
        'الحالة 01: ' + format_count(total + 1, 'دقيقة'),
        'الحفظ 02: ' + format_count(total + 2, 'مهمة'),
        'التأكيد 03: ' + format_count(total + 3, 'رسالة'),
        'أقل 04: ' + format_count(total + 4, 'ملف'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_023(entries=None):
    """تقرير حتمي 023 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'مهمة'),
        'التوسيع 01: ' + format_count(total + 1, 'رسالة'),
        'التفاصيل 02: ' + format_count(total + 2, 'رسالة'),
        'التصفية 03: ' + format_count(total + 3, 'بطاقة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_024(entries=None):
    """تقرير حتمي 024 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'دقيقة'),
        'التفاصيل 01: ' + format_count(total + 1, 'ملف'),
        'فشل 02: ' + format_count(total + 2, 'دقيقة'),
        'التحديث 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_025(entries=None):
    """تقرير حتمي 025 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'دقيقة'),
        'التفاصيل 01: ' + format_count(total + 1, 'بطاقة'),
        'التحديث 02: ' + format_count(total + 2, 'بطاقة'),
        'الإجراء 03: ' + format_count(total + 3, 'ملف'),
        'التفاصيل 04: ' + format_count(total + 4, 'مهمة'),
        'الطي 05: ' + format_count(total + 5, 'سطر'),
        'الفرز 06: ' + format_count(total + 6, 'تنبيه'),
        'المسح 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_026(entries=None):
    """تقرير حتمي 026 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'ملف'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'دقيقة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'مهمة'),
        'العرض 03: ' + format_count(total + 3, 'بطاقة'),
        'الحالة 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_027(entries=None):
    """تقرير حتمي 027 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'بطاقة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'تنبيه'),
        'الاسترجاع 02: ' + format_count(total + 2, 'مهمة'),
        'المزيد 03: ' + format_count(total + 3, 'أمر'),
        'الاسترجاع 04: ' + format_count(total + 4, 'سطر'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_028(entries=None):
    """تقرير حتمي 028 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'تنبيه'),
        'الطي 01: ' + format_count(total + 1, 'أمر'),
        'الطي 02: ' + format_count(total + 2, 'رسالة'),
        'التحديث 03: ' + format_count(total + 3, 'بطاقة'),
        'الترتيب 04: ' + format_count(total + 4, 'دقيقة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_bubbles_029(entries=None):
    """تقرير حتمي 029 لمساحة المحادثة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'ملف'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'دقيقة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'تنبيه'),
        'التفاصيل 03: ' + format_count(total + 3, 'رسالة'),
        'الإخفاء 04: ' + format_count(total + 4, 'أمر'),
        'التراجع 05: ' + format_count(total + 5, 'ملف'),
        'الترتيب 06: ' + format_count(total + 6, 'مهمة'),
        'الطي 07: ' + format_count(total + 7, 'ملف'),
        'التأكيد 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'ChatBubbles00Card', 'ChatBubbles01Card', 'ChatBubbles02Card', '_report_bubbles_001', '_report_bubbles_002', '_report_bubbles_003', '_report_bubbles_004', '_report_bubbles_005', '_report_bubbles_006', '_report_bubbles_007', '_report_bubbles_008', '_report_bubbles_009', '_report_bubbles_010', '_report_bubbles_011', '_report_bubbles_012', '_report_bubbles_013', '_report_bubbles_014', '_report_bubbles_015', '_report_bubbles_016', '_report_bubbles_017', '_report_bubbles_018', '_report_bubbles_019', '_report_bubbles_020', '_report_bubbles_021', '_report_bubbles_022', '_report_bubbles_023', '_report_bubbles_024', '_report_bubbles_025', '_report_bubbles_026', '_report_bubbles_027', '_report_bubbles_028', '_report_bubbles_029']
