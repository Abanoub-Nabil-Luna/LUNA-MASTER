# -*- coding: utf-8 -*-
"""مكونات واجهة الأشجار — حزمة expand رقم 09.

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
DEFAULTS = {'التوسيع': 41, 'الحالة': 66, 'العرض': 2, 'الحفظ': 44}
LABELS = {'action': 'المسح', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'مهمة'}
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


class TreesExpand00Card(QFrame):
    """بطاقة الأشجار — expand، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الأشجار · expand 09 · الحفظ'):
        super().__init__(parent)
        self.setObjectName('luna_gen_trees_expand_09_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'expand'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_trees_expand_09_00_header')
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


class TreesExpand01Card(QFrame):
    """بطاقة الأشجار — expand، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الأشجار · expand 09 · المسح'):
        super().__init__(parent)
        self.setObjectName('luna_gen_trees_expand_09_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'expand'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_trees_expand_09_01_header')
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


class TreesExpand02Card(QFrame):
    """بطاقة الأشجار — expand، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الأشجار · expand 09 · الحالة'):
        super().__init__(parent)
        self.setObjectName('luna_gen_trees_expand_09_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'expand'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_trees_expand_09_02_header')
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



def _report_expand_001(entries=None):
    """تقرير حتمي 001 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'بطاقة'),
        'الحفظ 01: ' + format_count(total + 1, 'رسالة'),
        'التفاصيل 02: ' + format_count(total + 2, 'دقيقة'),
        'الاسترجاع 03: ' + format_count(total + 3, 'بطاقة'),
        'الإجراء 04: ' + format_count(total + 4, 'مهمة'),
        'التوسيع 05: ' + format_count(total + 5, 'دقيقة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_002(entries=None):
    """تقرير حتمي 002 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'ملف'),
        'تم 01: ' + format_count(total + 1, 'دقيقة'),
        'فشل 02: ' + format_count(total + 2, 'بطاقة'),
        'الملخص 03: ' + format_count(total + 3, 'بطاقة'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'سطر'),
        'التوسيع 05: ' + format_count(total + 5, 'أمر'),
        'التصفية 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_003(entries=None):
    """تقرير حتمي 003 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'بطاقة'),
        'الحالة 01: ' + format_count(total + 1, 'تنبيه'),
        'التأكيد 02: ' + format_count(total + 2, 'ملف'),
        'فشل 03: ' + format_count(total + 3, 'رسالة'),
        'أقل 04: ' + format_count(total + 4, 'مهمة'),
        'التصفية 05: ' + format_count(total + 5, 'مهمة'),
        'التأكيد 06: ' + format_count(total + 6, 'أمر'),
        'التراجع 07: ' + format_count(total + 7, 'أمر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_004(entries=None):
    """تقرير حتمي 004 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'تنبيه'),
        'التوسيع 01: ' + format_count(total + 1, 'مهمة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'رسالة'),
        'الإخفاء 03: ' + format_count(total + 3, 'مهمة'),
        'التأكيد 04: ' + format_count(total + 4, 'أمر'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'تنبيه'),
        'التفاصيل 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_005(entries=None):
    """تقرير حتمي 005 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'أمر'),
        'التراجع 01: ' + format_count(total + 1, 'أمر'),
        'الملخص 02: ' + format_count(total + 2, 'تنبيه'),
        'الترتيب 03: ' + format_count(total + 3, 'أمر'),
        'التحديث 04: ' + format_count(total + 4, 'مهمة'),
        'التحديث 05: ' + format_count(total + 5, 'ملف'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'رسالة'),
        'البحث 07: ' + format_count(total + 7, 'تنبيه'),
        'الإجراء 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_006(entries=None):
    """تقرير حتمي 006 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'مهمة'),
        'التصفية 01: ' + format_count(total + 1, 'تنبيه'),
        'التحديث 02: ' + format_count(total + 2, 'ملف'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_007(entries=None):
    """تقرير حتمي 007 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'تنبيه'),
        'التأكيد 01: ' + format_count(total + 1, 'مهمة'),
        'التفاصيل 02: ' + format_count(total + 2, 'مهمة'),
        'التصفية 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_008(entries=None):
    """تقرير حتمي 008 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'ملف'),
        'البحث 01: ' + format_count(total + 1, 'مهمة'),
        'التراجع 02: ' + format_count(total + 2, 'سطر'),
        'أقل 03: ' + format_count(total + 3, 'دقيقة'),
        'التراجع 04: ' + format_count(total + 4, 'دقيقة'),
        'أقل 05: ' + format_count(total + 5, 'سطر'),
        'الإخفاء 06: ' + format_count(total + 6, 'تنبيه'),
        'التأكيد 07: ' + format_count(total + 7, 'تنبيه'),
        'الحالة 08: ' + format_count(total + 8, 'رسالة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_009(entries=None):
    """تقرير حتمي 009 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'بطاقة'),
        'التراجع 01: ' + format_count(total + 1, 'أمر'),
        'التوسيع 02: ' + format_count(total + 2, 'سطر'),
        'التوسيع 03: ' + format_count(total + 3, 'مهمة'),
        'التأكيد 04: ' + format_count(total + 4, 'سطر'),
        'الإخفاء 05: ' + format_count(total + 5, 'ملف'),
        'التحديث 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_010(entries=None):
    """تقرير حتمي 010 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'مهمة'),
        'الاسترجاع 01: ' + format_count(total + 1, 'رسالة'),
        'المسح 02: ' + format_count(total + 2, 'أمر'),
        'تم 03: ' + format_count(total + 3, 'مهمة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_011(entries=None):
    """تقرير حتمي 011 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'أمر'),
        'الحفظ 01: ' + format_count(total + 1, 'ملف'),
        'التراجع 02: ' + format_count(total + 2, 'ملف'),
        'الإجراء 03: ' + format_count(total + 3, 'دقيقة'),
        'البحث 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_012(entries=None):
    """تقرير حتمي 012 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'مهمة'),
        'أقل 01: ' + format_count(total + 1, 'سطر'),
        'التأكيد 02: ' + format_count(total + 2, 'أمر'),
        'العرض 03: ' + format_count(total + 3, 'أمر'),
        'التصفية 04: ' + format_count(total + 4, 'بطاقة'),
        'الحالة 05: ' + format_count(total + 5, 'دقيقة'),
        'الإخفاء 06: ' + format_count(total + 6, 'بطاقة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_013(entries=None):
    """تقرير حتمي 013 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'مهمة'),
        'المزيد 01: ' + format_count(total + 1, 'بطاقة'),
        'المزيد 02: ' + format_count(total + 2, 'مهمة'),
        'المسح 03: ' + format_count(total + 3, 'رسالة'),
        'الترتيب 04: ' + format_count(total + 4, 'دقيقة'),
        'الإخفاء 05: ' + format_count(total + 5, 'سطر'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'بطاقة'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'مهمة'),
        'الفرز 08: ' + format_count(total + 8, 'رسالة'),
        'الاسترجاع 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_014(entries=None):
    """تقرير حتمي 014 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'دقيقة'),
        'التوسيع 01: ' + format_count(total + 1, 'أمر'),
        'التوسيع 02: ' + format_count(total + 2, 'دقيقة'),
        'فشل 03: ' + format_count(total + 3, 'تنبيه'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_015(entries=None):
    """تقرير حتمي 015 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'ملف'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'أمر'),
        'الترتيب 02: ' + format_count(total + 2, 'بطاقة'),
        'الإخفاء 03: ' + format_count(total + 3, 'ملف'),
        'أقل 04: ' + format_count(total + 4, 'ملف'),
        'الفرز 05: ' + format_count(total + 5, 'مهمة'),
        'الفرز 06: ' + format_count(total + 6, 'سطر'),
        'التراجع 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_016(entries=None):
    """تقرير حتمي 016 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'دقيقة'),
        'الترتيب 01: ' + format_count(total + 1, 'ملف'),
        'أقل 02: ' + format_count(total + 2, 'رسالة'),
        'التراجع 03: ' + format_count(total + 3, 'أمر'),
        'الحفظ 04: ' + format_count(total + 4, 'أمر'),
        'أقل 05: ' + format_count(total + 5, 'أمر'),
        'البحث 06: ' + format_count(total + 6, 'تنبيه'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'سطر'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_017(entries=None):
    """تقرير حتمي 017 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'بطاقة'),
        'الإجراء 01: ' + format_count(total + 1, 'رسالة'),
        'الترتيب 02: ' + format_count(total + 2, 'بطاقة'),
        'التوسيع 03: ' + format_count(total + 3, 'رسالة'),
        'المسح 04: ' + format_count(total + 4, 'أمر'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'رسالة'),
        'تم 06: ' + format_count(total + 6, 'بطاقة'),
        'الإخفاء 07: ' + format_count(total + 7, 'أمر'),
        'التراجع 08: ' + format_count(total + 8, 'ملف'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_018(entries=None):
    """تقرير حتمي 018 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'ملف'),
        'التحديث 01: ' + format_count(total + 1, 'أمر'),
        'التفاصيل 02: ' + format_count(total + 2, 'ملف'),
        'الحفظ 03: ' + format_count(total + 3, 'رسالة'),
        'التصفية 04: ' + format_count(total + 4, 'ملف'),
        'الترتيب 05: ' + format_count(total + 5, 'بطاقة'),
        'الملخص 06: ' + format_count(total + 6, 'ملف'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_019(entries=None):
    """تقرير حتمي 019 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'تنبيه'),
        'الطي 01: ' + format_count(total + 1, 'دقيقة'),
        'تم 02: ' + format_count(total + 2, 'أمر'),
        'فشل 03: ' + format_count(total + 3, 'أمر'),
        'التوسيع 04: ' + format_count(total + 4, 'سطر'),
        'المزيد 05: ' + format_count(total + 5, 'بطاقة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_020(entries=None):
    """تقرير حتمي 020 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'دقيقة'),
        'الإخفاء 01: ' + format_count(total + 1, 'أمر'),
        'الملخص 02: ' + format_count(total + 2, 'سطر'),
        'التفاصيل 03: ' + format_count(total + 3, 'دقيقة'),
        'الإخفاء 04: ' + format_count(total + 4, 'سطر'),
        'المزيد 05: ' + format_count(total + 5, 'رسالة'),
        'الاسترجاع 06: ' + format_count(total + 6, 'مهمة'),
        'الإخفاء 07: ' + format_count(total + 7, 'سطر'),
        'الترتيب 08: ' + format_count(total + 8, 'مهمة'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_021(entries=None):
    """تقرير حتمي 021 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'ملف'),
        'التحديث 01: ' + format_count(total + 1, 'ملف'),
        'العرض 02: ' + format_count(total + 2, 'دقيقة'),
        'تم 03: ' + format_count(total + 3, 'سطر'),
        'الملخص 04: ' + format_count(total + 4, 'دقيقة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_022(entries=None):
    """تقرير حتمي 022 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'أمر'),
        'الطي 01: ' + format_count(total + 1, 'سطر'),
        'التأكيد 02: ' + format_count(total + 2, 'بطاقة'),
        'التوسيع 03: ' + format_count(total + 3, 'مهمة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_023(entries=None):
    """تقرير حتمي 023 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'تنبيه'),
        'التفاصيل 01: ' + format_count(total + 1, 'رسالة'),
        'التحديث 02: ' + format_count(total + 2, 'تنبيه'),
        'الفرز 03: ' + format_count(total + 3, 'سطر'),
        'التراجع 04: ' + format_count(total + 4, 'رسالة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_024(entries=None):
    """تقرير حتمي 024 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'بطاقة'),
        'التأكيد 01: ' + format_count(total + 1, 'أمر'),
        'الاسترجاع 02: ' + format_count(total + 2, 'دقيقة'),
        'أقل 03: ' + format_count(total + 3, 'تنبيه'),
        'الفرز 04: ' + format_count(total + 4, 'مهمة'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'دقيقة'),
        'الترتيب 06: ' + format_count(total + 6, 'أمر'),
        'تم 07: ' + format_count(total + 7, 'رسالة'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_025(entries=None):
    """تقرير حتمي 025 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'أمر'),
        'البحث 01: ' + format_count(total + 1, 'مهمة'),
        'التأكيد 02: ' + format_count(total + 2, 'بطاقة'),
        'العرض 03: ' + format_count(total + 3, 'مهمة'),
        'التأكيد 04: ' + format_count(total + 4, 'سطر'),
        'التحديث 05: ' + format_count(total + 5, 'مهمة'),
        'العرض 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_026(entries=None):
    """تقرير حتمي 026 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'سطر'),
        'الحالة 01: ' + format_count(total + 1, 'أمر'),
        'تم 02: ' + format_count(total + 2, 'دقيقة'),
        'الحالة 03: ' + format_count(total + 3, 'ملف'),
        'التوسيع 04: ' + format_count(total + 4, 'تنبيه'),
        'الترتيب 05: ' + format_count(total + 5, 'ملف'),
        'الاسترجاع 06: ' + format_count(total + 6, 'تنبيه'),
        'الحالة 07: ' + format_count(total + 7, 'دقيقة'),
        'فشل 08: ' + format_count(total + 8, 'بطاقة'),
        'البحث 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_027(entries=None):
    """تقرير حتمي 027 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'رسالة'),
        'الحالة 01: ' + format_count(total + 1, 'بطاقة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'رسالة'),
        'الملخص 03: ' + format_count(total + 3, 'ملف'),
        'الفرز 04: ' + format_count(total + 4, 'بطاقة'),
        'الطي 05: ' + format_count(total + 5, 'تنبيه'),
        'الملخص 06: ' + format_count(total + 6, 'بطاقة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_expand_028(entries=None):
    """تقرير حتمي 028 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'رسالة'),
        'الطي 01: ' + format_count(total + 1, 'سطر'),
        'التراجع 02: ' + format_count(total + 2, 'مهمة'),
        'الإجراء 03: ' + format_count(total + 3, 'دقيقة'),
        'الطي 04: ' + format_count(total + 4, 'دقيقة'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'سطر'),
        'أقل 06: ' + format_count(total + 6, 'أمر'),
        'الاسترجاع 07: ' + format_count(total + 7, 'أمر'),
        'الفرز 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'TreesExpand00Card', 'TreesExpand01Card', 'TreesExpand02Card', '_report_expand_001', '_report_expand_002', '_report_expand_003', '_report_expand_004', '_report_expand_005', '_report_expand_006', '_report_expand_007', '_report_expand_008', '_report_expand_009', '_report_expand_010', '_report_expand_011', '_report_expand_012', '_report_expand_013', '_report_expand_014', '_report_expand_015', '_report_expand_016', '_report_expand_017', '_report_expand_018', '_report_expand_019', '_report_expand_020', '_report_expand_021', '_report_expand_022', '_report_expand_023', '_report_expand_024', '_report_expand_025', '_report_expand_026', '_report_expand_027', '_report_expand_028']
