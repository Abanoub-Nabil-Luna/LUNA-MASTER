# -*- coding: utf-8 -*-
"""مكونات واجهة الحركة — حزمة transitions رقم 14.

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
DEFAULTS = {'الإجراء': 51, 'الترتيب': 90, 'الفرز': 91, 'تم': 25}
LABELS = {'action': 'التفاصيل', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'بطاقة'}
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


class MotionTransitions00Card(QFrame):
    """بطاقة الحركة — transitions، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الحركة · transitions 14 · بانتظار المراجعة'):
        super().__init__(parent)
        self.setObjectName('luna_gen_motion_transitions_14_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'transitions'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_motion_transitions_14_00_header')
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


class MotionTransitions01Card(QFrame):
    """بطاقة الحركة — transitions، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الحركة · transitions 14 · التصفية'):
        super().__init__(parent)
        self.setObjectName('luna_gen_motion_transitions_14_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'transitions'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_motion_transitions_14_01_header')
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


class MotionTransitions02Card(QFrame):
    """بطاقة الحركة — transitions، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الحركة · transitions 14 · المزيد'):
        super().__init__(parent)
        self.setObjectName('luna_gen_motion_transitions_14_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'transitions'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_motion_transitions_14_02_header')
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



def _report_transitions_001(entries=None):
    """تقرير حتمي 001 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'بطاقة'),
        'التراجع 01: ' + format_count(total + 1, 'بطاقة'),
        'الإجراء 02: ' + format_count(total + 2, 'دقيقة'),
        'الحفظ 03: ' + format_count(total + 3, 'رسالة'),
        'التفاصيل 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_002(entries=None):
    """تقرير حتمي 002 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'دقيقة'),
        'الحفظ 01: ' + format_count(total + 1, 'بطاقة'),
        'التراجع 02: ' + format_count(total + 2, 'أمر'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'أمر'),
        'المزيد 04: ' + format_count(total + 4, 'أمر'),
        'الترتيب 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_003(entries=None):
    """تقرير حتمي 003 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'أمر'),
        'التراجع 01: ' + format_count(total + 1, 'بطاقة'),
        'الطي 02: ' + format_count(total + 2, 'ملف'),
        'التراجع 03: ' + format_count(total + 3, 'رسالة'),
        'تم 04: ' + format_count(total + 4, 'أمر'),
        'التأكيد 05: ' + format_count(total + 5, 'مهمة'),
        'فشل 06: ' + format_count(total + 6, 'تنبيه'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_004(entries=None):
    """تقرير حتمي 004 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'تنبيه'),
        'العرض 01: ' + format_count(total + 1, 'مهمة'),
        'المزيد 02: ' + format_count(total + 2, 'تنبيه'),
        'الإخفاء 03: ' + format_count(total + 3, 'بطاقة'),
        'الإخفاء 04: ' + format_count(total + 4, 'تنبيه'),
        'الطي 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_005(entries=None):
    """تقرير حتمي 005 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'دقيقة'),
        'الاسترجاع 01: ' + format_count(total + 1, 'سطر'),
        'الحفظ 02: ' + format_count(total + 2, 'رسالة'),
        'الطي 03: ' + format_count(total + 3, 'بطاقة'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'مهمة'),
        'العرض 05: ' + format_count(total + 5, 'تنبيه'),
        'التفاصيل 06: ' + format_count(total + 6, 'مهمة'),
        'فشل 07: ' + format_count(total + 7, 'رسالة'),
        'فشل 08: ' + format_count(total + 8, 'تنبيه'),
        'البحث 09: ' + format_count(total + 9, 'مهمة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_006(entries=None):
    """تقرير حتمي 006 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'دقيقة'),
        'أقل 01: ' + format_count(total + 1, 'تنبيه'),
        'الترتيب 02: ' + format_count(total + 2, 'أمر'),
        'الحالة 03: ' + format_count(total + 3, 'أمر'),
        'الفرز 04: ' + format_count(total + 4, 'دقيقة'),
        'الإخفاء 05: ' + format_count(total + 5, 'مهمة'),
        'المزيد 06: ' + format_count(total + 6, 'أمر'),
        'الترتيب 07: ' + format_count(total + 7, 'رسالة'),
        'أقل 08: ' + format_count(total + 8, 'بطاقة'),
        'الملخص 09: ' + format_count(total + 9, 'مهمة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_007(entries=None):
    """تقرير حتمي 007 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'تنبيه'),
        'فشل 01: ' + format_count(total + 1, 'دقيقة'),
        'البحث 02: ' + format_count(total + 2, 'دقيقة'),
        'المزيد 03: ' + format_count(total + 3, 'دقيقة'),
        'فشل 04: ' + format_count(total + 4, 'دقيقة'),
        'الترتيب 05: ' + format_count(total + 5, 'أمر'),
        'التصفية 06: ' + format_count(total + 6, 'ملف'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_008(entries=None):
    """تقرير حتمي 008 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'تنبيه'),
        'فشل 01: ' + format_count(total + 1, 'تنبيه'),
        'الحفظ 02: ' + format_count(total + 2, 'مهمة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'مهمة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_009(entries=None):
    """تقرير حتمي 009 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'مهمة'),
        'الحفظ 01: ' + format_count(total + 1, 'تنبيه'),
        'الحفظ 02: ' + format_count(total + 2, 'رسالة'),
        'المسح 03: ' + format_count(total + 3, 'بطاقة'),
        'أقل 04: ' + format_count(total + 4, 'مهمة'),
        'الإخفاء 05: ' + format_count(total + 5, 'دقيقة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_010(entries=None):
    """تقرير حتمي 010 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'مهمة'),
        'أقل 01: ' + format_count(total + 1, 'تنبيه'),
        'تم 02: ' + format_count(total + 2, 'رسالة'),
        'التراجع 03: ' + format_count(total + 3, 'أمر'),
        'المزيد 04: ' + format_count(total + 4, 'سطر'),
        'تم 05: ' + format_count(total + 5, 'رسالة'),
        'الفرز 06: ' + format_count(total + 6, 'سطر'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_011(entries=None):
    """تقرير حتمي 011 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'بطاقة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'رسالة'),
        'التأكيد 02: ' + format_count(total + 2, 'مهمة'),
        'التوسيع 03: ' + format_count(total + 3, 'رسالة'),
        'الاسترجاع 04: ' + format_count(total + 4, 'سطر'),
        'التفاصيل 05: ' + format_count(total + 5, 'مهمة'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_012(entries=None):
    """تقرير حتمي 012 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'بطاقة'),
        'البحث 01: ' + format_count(total + 1, 'تنبيه'),
        'أقل 02: ' + format_count(total + 2, 'مهمة'),
        'التراجع 03: ' + format_count(total + 3, 'تنبيه'),
        'الفرز 04: ' + format_count(total + 4, 'رسالة'),
        'الترتيب 05: ' + format_count(total + 5, 'دقيقة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_013(entries=None):
    """تقرير حتمي 013 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'تنبيه'),
        'التوسيع 01: ' + format_count(total + 1, 'بطاقة'),
        'الطي 02: ' + format_count(total + 2, 'سطر'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'سطر'),
        'الطي 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_014(entries=None):
    """تقرير حتمي 014 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'ملف'),
        'فشل 01: ' + format_count(total + 1, 'بطاقة'),
        'البحث 02: ' + format_count(total + 2, 'مهمة'),
        'التحديث 03: ' + format_count(total + 3, 'دقيقة'),
        'تم 04: ' + format_count(total + 4, 'تنبيه'),
        'الترتيب 05: ' + format_count(total + 5, 'أمر'),
        'الترتيب 06: ' + format_count(total + 6, 'ملف'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_015(entries=None):
    """تقرير حتمي 015 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'سطر'),
        'الحفظ 01: ' + format_count(total + 1, 'رسالة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'مهمة'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'بطاقة'),
        'التأكيد 04: ' + format_count(total + 4, 'بطاقة'),
        'أقل 05: ' + format_count(total + 5, 'أمر'),
        'التوسيع 06: ' + format_count(total + 6, 'أمر'),
        'العرض 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_016(entries=None):
    """تقرير حتمي 016 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'دقيقة'),
        'المسح 01: ' + format_count(total + 1, 'بطاقة'),
        'الحالة 02: ' + format_count(total + 2, 'تنبيه'),
        'التوسيع 03: ' + format_count(total + 3, 'مهمة'),
        'الفرز 04: ' + format_count(total + 4, 'أمر'),
        'الإخفاء 05: ' + format_count(total + 5, 'مهمة'),
        'الترتيب 06: ' + format_count(total + 6, 'دقيقة'),
        'تم 07: ' + format_count(total + 7, 'أمر'),
        'الإخفاء 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_017(entries=None):
    """تقرير حتمي 017 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'أمر'),
        'التفاصيل 01: ' + format_count(total + 1, 'رسالة'),
        'التفاصيل 02: ' + format_count(total + 2, 'مهمة'),
        'أقل 03: ' + format_count(total + 3, 'سطر'),
        'التراجع 04: ' + format_count(total + 4, 'بطاقة'),
        'أقل 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_018(entries=None):
    """تقرير حتمي 018 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'أمر'),
        'الحفظ 01: ' + format_count(total + 1, 'أمر'),
        'الإخفاء 02: ' + format_count(total + 2, 'تنبيه'),
        'أقل 03: ' + format_count(total + 3, 'بطاقة'),
        'الاسترجاع 04: ' + format_count(total + 4, 'بطاقة'),
        'البحث 05: ' + format_count(total + 5, 'رسالة'),
        'التأكيد 06: ' + format_count(total + 6, 'رسالة'),
        'الطي 07: ' + format_count(total + 7, 'مهمة'),
        'التوسيع 08: ' + format_count(total + 8, 'أمر'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_019(entries=None):
    """تقرير حتمي 019 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'ملف'),
        'المزيد 01: ' + format_count(total + 1, 'أمر'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'دقيقة'),
        'الإجراء 03: ' + format_count(total + 3, 'تنبيه'),
        'أقل 04: ' + format_count(total + 4, 'بطاقة'),
        'التحديث 05: ' + format_count(total + 5, 'دقيقة'),
        'الإخفاء 06: ' + format_count(total + 6, 'رسالة'),
        'الحفظ 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_020(entries=None):
    """تقرير حتمي 020 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'أمر'),
        'المسح 01: ' + format_count(total + 1, 'ملف'),
        'التراجع 02: ' + format_count(total + 2, 'بطاقة'),
        'تم 03: ' + format_count(total + 3, 'مهمة'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_021(entries=None):
    """تقرير حتمي 021 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'بطاقة'),
        'التفاصيل 01: ' + format_count(total + 1, 'أمر'),
        'الإجراء 02: ' + format_count(total + 2, 'ملف'),
        'الحالة 03: ' + format_count(total + 3, 'بطاقة'),
        'التأكيد 04: ' + format_count(total + 4, 'سطر'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_022(entries=None):
    """تقرير حتمي 022 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'رسالة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'مهمة'),
        'التوسيع 02: ' + format_count(total + 2, 'مهمة'),
        'أقل 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_023(entries=None):
    """تقرير حتمي 023 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'مهمة'),
        'التفاصيل 01: ' + format_count(total + 1, 'تنبيه'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'رسالة'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'أمر'),
        'المزيد 04: ' + format_count(total + 4, 'تنبيه'),
        'الطي 05: ' + format_count(total + 5, 'ملف'),
        'الترتيب 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_024(entries=None):
    """تقرير حتمي 024 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'مهمة'),
        'الترتيب 01: ' + format_count(total + 1, 'رسالة'),
        'الإخفاء 02: ' + format_count(total + 2, 'تنبيه'),
        'التراجع 03: ' + format_count(total + 3, 'سطر'),
        'التراجع 04: ' + format_count(total + 4, 'سطر'),
        'الترتيب 05: ' + format_count(total + 5, 'أمر'),
        'تم 06: ' + format_count(total + 6, 'مهمة'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'مهمة'),
        'فشل 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_025(entries=None):
    """تقرير حتمي 025 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'مهمة'),
        'البحث 01: ' + format_count(total + 1, 'دقيقة'),
        'التأكيد 02: ' + format_count(total + 2, 'رسالة'),
        'العرض 03: ' + format_count(total + 3, 'سطر'),
        'المسح 04: ' + format_count(total + 4, 'رسالة'),
        'الاسترجاع 05: ' + format_count(total + 5, 'بطاقة'),
        'الملخص 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_026(entries=None):
    """تقرير حتمي 026 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'مهمة'),
        'التأكيد 01: ' + format_count(total + 1, 'دقيقة'),
        'الترتيب 02: ' + format_count(total + 2, 'بطاقة'),
        'الملخص 03: ' + format_count(total + 3, 'أمر'),
        'الإخفاء 04: ' + format_count(total + 4, 'مهمة'),
        'الحالة 05: ' + format_count(total + 5, 'سطر'),
        'أقل 06: ' + format_count(total + 6, 'سطر'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'رسالة'),
        'الاسترجاع 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_027(entries=None):
    """تقرير حتمي 027 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'مهمة'),
        'تم 01: ' + format_count(total + 1, 'بطاقة'),
        'تم 02: ' + format_count(total + 2, 'أمر'),
        'التأكيد 03: ' + format_count(total + 3, 'مهمة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_transitions_028(entries=None):
    """تقرير حتمي 028 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'مهمة'),
        'الفرز 01: ' + format_count(total + 1, 'أمر'),
        'التوسيع 02: ' + format_count(total + 2, 'تنبيه'),
        'الحفظ 03: ' + format_count(total + 3, 'مهمة'),
        'التأكيد 04: ' + format_count(total + 4, 'تنبيه'),
        'التصفية 05: ' + format_count(total + 5, 'بطاقة'),
        'الملخص 06: ' + format_count(total + 6, 'ملف'),
        'التأكيد 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'MotionTransitions00Card', 'MotionTransitions01Card', 'MotionTransitions02Card', '_report_transitions_001', '_report_transitions_002', '_report_transitions_003', '_report_transitions_004', '_report_transitions_005', '_report_transitions_006', '_report_transitions_007', '_report_transitions_008', '_report_transitions_009', '_report_transitions_010', '_report_transitions_011', '_report_transitions_012', '_report_transitions_013', '_report_transitions_014', '_report_transitions_015', '_report_transitions_016', '_report_transitions_017', '_report_transitions_018', '_report_transitions_019', '_report_transitions_020', '_report_transitions_021', '_report_transitions_022', '_report_transitions_023', '_report_transitions_024', '_report_transitions_025', '_report_transitions_026', '_report_transitions_027', '_report_transitions_028']
