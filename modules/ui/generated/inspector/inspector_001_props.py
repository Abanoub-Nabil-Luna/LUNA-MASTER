# -*- coding: utf-8 -*-
"""مكونات واجهة الفاحص — حزمة props رقم 01.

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
DEFAULTS = {'بانتظار_المراجعة': 65, 'المزيد': 99, 'الحالة': 79, 'الفرز': 91, 'أقل': 18, 'فشل': 69}
LABELS = {'action': 'البحث', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'رسالة'}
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


class InspectorProps00Card(QFrame):
    """بطاقة الفاحص — props، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الفاحص · props 01 · الملخص'):
        super().__init__(parent)
        self.setObjectName('luna_gen_inspector_props_01_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'props'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_inspector_props_01_00_header')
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


class InspectorProps01Card(QFrame):
    """بطاقة الفاحص — props، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الفاحص · props 01 · المسح'):
        super().__init__(parent)
        self.setObjectName('luna_gen_inspector_props_01_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'props'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_inspector_props_01_01_header')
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


class InspectorProps02Card(QFrame):
    """بطاقة الفاحص — props، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الفاحص · props 01 · المزيد'):
        super().__init__(parent)
        self.setObjectName('luna_gen_inspector_props_01_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'props'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_inspector_props_01_02_header')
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



def _report_props_001(entries=None):
    """تقرير حتمي 001 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'مهمة'),
        'التأكيد 01: ' + format_count(total + 1, 'دقيقة'),
        'الطي 02: ' + format_count(total + 2, 'مهمة'),
        'الترتيب 03: ' + format_count(total + 3, 'أمر'),
        'الاسترجاع 04: ' + format_count(total + 4, 'مهمة'),
        'التفاصيل 05: ' + format_count(total + 5, 'رسالة'),
        'فشل 06: ' + format_count(total + 6, 'رسالة'),
        'المسح 07: ' + format_count(total + 7, 'سطر'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_002(entries=None):
    """تقرير حتمي 002 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'ملف'),
        'التصفية 01: ' + format_count(total + 1, 'بطاقة'),
        'البحث 02: ' + format_count(total + 2, 'بطاقة'),
        'التراجع 03: ' + format_count(total + 3, 'بطاقة'),
        'العرض 04: ' + format_count(total + 4, 'دقيقة'),
        'الحفظ 05: ' + format_count(total + 5, 'مهمة'),
        'الاسترجاع 06: ' + format_count(total + 6, 'مهمة'),
        'تم 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_003(entries=None):
    """تقرير حتمي 003 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'دقيقة'),
        'العرض 01: ' + format_count(total + 1, 'دقيقة'),
        'الفرز 02: ' + format_count(total + 2, 'مهمة'),
        'الحفظ 03: ' + format_count(total + 3, 'دقيقة'),
        'الفرز 04: ' + format_count(total + 4, 'ملف'),
        'فشل 05: ' + format_count(total + 5, 'سطر'),
        'أقل 06: ' + format_count(total + 6, 'رسالة'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_004(entries=None):
    """تقرير حتمي 004 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'سطر'),
        'التصفية 01: ' + format_count(total + 1, 'أمر'),
        'البحث 02: ' + format_count(total + 2, 'ملف'),
        'العرض 03: ' + format_count(total + 3, 'بطاقة'),
        'العرض 04: ' + format_count(total + 4, 'ملف'),
        'الاسترجاع 05: ' + format_count(total + 5, 'دقيقة'),
        'أقل 06: ' + format_count(total + 6, 'رسالة'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'أمر'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_005(entries=None):
    """تقرير حتمي 005 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'دقيقة'),
        'الترتيب 01: ' + format_count(total + 1, 'رسالة'),
        'التحديث 02: ' + format_count(total + 2, 'تنبيه'),
        'المسح 03: ' + format_count(total + 3, 'ملف'),
        'أقل 04: ' + format_count(total + 4, 'تنبيه'),
        'التوسيع 05: ' + format_count(total + 5, 'بطاقة'),
        'البحث 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_006(entries=None):
    """تقرير حتمي 006 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'تنبيه'),
        'الاسترجاع 01: ' + format_count(total + 1, 'أمر'),
        'المسح 02: ' + format_count(total + 2, 'ملف'),
        'الاسترجاع 03: ' + format_count(total + 3, 'أمر'),
        'الفرز 04: ' + format_count(total + 4, 'ملف'),
        'الإجراء 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_007(entries=None):
    """تقرير حتمي 007 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'دقيقة'),
        'فشل 01: ' + format_count(total + 1, 'بطاقة'),
        'التفاصيل 02: ' + format_count(total + 2, 'أمر'),
        'الإخفاء 03: ' + format_count(total + 3, 'دقيقة'),
        'الملخص 04: ' + format_count(total + 4, 'دقيقة'),
        'الاسترجاع 05: ' + format_count(total + 5, 'تنبيه'),
        'التراجع 06: ' + format_count(total + 6, 'أمر'),
        'الحالة 07: ' + format_count(total + 7, 'أمر'),
        'المسح 08: ' + format_count(total + 8, 'أمر'),
        'التفاصيل 09: ' + format_count(total + 9, 'رسالة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_008(entries=None):
    """تقرير حتمي 008 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'بطاقة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'رسالة'),
        'المزيد 02: ' + format_count(total + 2, 'سطر'),
        'الإخفاء 03: ' + format_count(total + 3, 'بطاقة'),
        'الحالة 04: ' + format_count(total + 4, 'دقيقة'),
        'الملخص 05: ' + format_count(total + 5, 'ملف'),
        'التصفية 06: ' + format_count(total + 6, 'أمر'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'أمر'),
        'التصفية 08: ' + format_count(total + 8, 'رسالة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_009(entries=None):
    """تقرير حتمي 009 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'رسالة'),
        'الفرز 01: ' + format_count(total + 1, 'تنبيه'),
        'المسح 02: ' + format_count(total + 2, 'رسالة'),
        'المزيد 03: ' + format_count(total + 3, 'ملف'),
        'المزيد 04: ' + format_count(total + 4, 'ملف'),
        'التوسيع 05: ' + format_count(total + 5, 'دقيقة'),
        'أقل 06: ' + format_count(total + 6, 'ملف'),
        'التفاصيل 07: ' + format_count(total + 7, 'ملف'),
        'التصفية 08: ' + format_count(total + 8, 'تنبيه'),
        'فشل 09: ' + format_count(total + 9, 'دقيقة'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_010(entries=None):
    """تقرير حتمي 010 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'تنبيه'),
        'المزيد 01: ' + format_count(total + 1, 'رسالة'),
        'المسح 02: ' + format_count(total + 2, 'مهمة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'سطر'),
        'التفاصيل 04: ' + format_count(total + 4, 'بطاقة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_011(entries=None):
    """تقرير حتمي 011 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'دقيقة'),
        'أقل 01: ' + format_count(total + 1, 'رسالة'),
        'المسح 02: ' + format_count(total + 2, 'دقيقة'),
        'العرض 03: ' + format_count(total + 3, 'دقيقة'),
        'الترتيب 04: ' + format_count(total + 4, 'ملف'),
        'الطي 05: ' + format_count(total + 5, 'تنبيه'),
        'الحالة 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_012(entries=None):
    """تقرير حتمي 012 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'رسالة'),
        'الفرز 01: ' + format_count(total + 1, 'بطاقة'),
        'التأكيد 02: ' + format_count(total + 2, 'بطاقة'),
        'الحالة 03: ' + format_count(total + 3, 'ملف'),
        'الطي 04: ' + format_count(total + 4, 'دقيقة'),
        'الطي 05: ' + format_count(total + 5, 'تنبيه'),
        'الحالة 06: ' + format_count(total + 6, 'ملف'),
        'الإخفاء 07: ' + format_count(total + 7, 'رسالة'),
        'التأكيد 08: ' + format_count(total + 8, 'تنبيه'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_013(entries=None):
    """تقرير حتمي 013 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'ملف'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'سطر'),
        'المزيد 02: ' + format_count(total + 2, 'بطاقة'),
        'البحث 03: ' + format_count(total + 3, 'بطاقة'),
        'الطي 04: ' + format_count(total + 4, 'دقيقة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_014(entries=None):
    """تقرير حتمي 014 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'دقيقة'),
        'التصفية 01: ' + format_count(total + 1, 'ملف'),
        'الفرز 02: ' + format_count(total + 2, 'بطاقة'),
        'الحالة 03: ' + format_count(total + 3, 'تنبيه'),
        'التوسيع 04: ' + format_count(total + 4, 'ملف'),
        'التأكيد 05: ' + format_count(total + 5, 'تنبيه'),
        'أقل 06: ' + format_count(total + 6, 'بطاقة'),
        'الإخفاء 07: ' + format_count(total + 7, 'دقيقة'),
        'الترتيب 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_015(entries=None):
    """تقرير حتمي 015 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'أمر'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'سطر'),
        'الفرز 02: ' + format_count(total + 2, 'أمر'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'بطاقة'),
        'الطي 04: ' + format_count(total + 4, 'تنبيه'),
        'التوسيع 05: ' + format_count(total + 5, 'رسالة'),
        'تم 06: ' + format_count(total + 6, 'تنبيه'),
        'الفرز 07: ' + format_count(total + 7, 'رسالة'),
        'بانتظار المراجعة 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_016(entries=None):
    """تقرير حتمي 016 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'دقيقة'),
        'الملخص 01: ' + format_count(total + 1, 'مهمة'),
        'التوسيع 02: ' + format_count(total + 2, 'ملف'),
        'تم 03: ' + format_count(total + 3, 'أمر'),
        'التراجع 04: ' + format_count(total + 4, 'ملف'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_017(entries=None):
    """تقرير حتمي 017 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'بطاقة'),
        'فشل 01: ' + format_count(total + 1, 'سطر'),
        'الاسترجاع 02: ' + format_count(total + 2, 'ملف'),
        'أقل 03: ' + format_count(total + 3, 'أمر'),
        'الفرز 04: ' + format_count(total + 4, 'أمر'),
        'الفرز 05: ' + format_count(total + 5, 'دقيقة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_018(entries=None):
    """تقرير حتمي 018 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'أمر'),
        'الفرز 01: ' + format_count(total + 1, 'مهمة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'تنبيه'),
        'المزيد 03: ' + format_count(total + 3, 'سطر'),
        'التراجع 04: ' + format_count(total + 4, 'أمر'),
        'التأكيد 05: ' + format_count(total + 5, 'بطاقة'),
        'الحفظ 06: ' + format_count(total + 6, 'ملف'),
        'الإخفاء 07: ' + format_count(total + 7, 'سطر'),
        'المزيد 08: ' + format_count(total + 8, 'سطر'),
        'التحديث 09: ' + format_count(total + 9, 'بطاقة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_019(entries=None):
    """تقرير حتمي 019 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'سطر'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'ملف'),
        'العرض 02: ' + format_count(total + 2, 'سطر'),
        'الحفظ 03: ' + format_count(total + 3, 'سطر'),
        'فشل 04: ' + format_count(total + 4, 'رسالة'),
        'الملخص 05: ' + format_count(total + 5, 'تنبيه'),
        'الفرز 06: ' + format_count(total + 6, 'تنبيه'),
        'الحفظ 07: ' + format_count(total + 7, 'سطر'),
        'الطي 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_020(entries=None):
    """تقرير حتمي 020 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'تنبيه'),
        'المزيد 01: ' + format_count(total + 1, 'ملف'),
        'التفاصيل 02: ' + format_count(total + 2, 'بطاقة'),
        'الترتيب 03: ' + format_count(total + 3, 'مهمة'),
        'البحث 04: ' + format_count(total + 4, 'رسالة'),
        'العرض 05: ' + format_count(total + 5, 'رسالة'),
        'فشل 06: ' + format_count(total + 6, 'سطر'),
        'أقل 07: ' + format_count(total + 7, 'دقيقة'),
        'التفاصيل 08: ' + format_count(total + 8, 'مهمة'),
        'الترتيب 09: ' + format_count(total + 9, 'مهمة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_021(entries=None):
    """تقرير حتمي 021 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'تنبيه'),
        'الملخص 01: ' + format_count(total + 1, 'ملف'),
        'التوسيع 02: ' + format_count(total + 2, 'أمر'),
        'الإجراء 03: ' + format_count(total + 3, 'مهمة'),
        'الفرز 04: ' + format_count(total + 4, 'مهمة'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'بطاقة'),
        'التحديث 06: ' + format_count(total + 6, 'مهمة'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'بطاقة'),
        'بانتظار المراجعة 08: ' + format_count(total + 8, 'مهمة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_022(entries=None):
    """تقرير حتمي 022 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'مهمة'),
        'الإخفاء 01: ' + format_count(total + 1, 'تنبيه'),
        'الفرز 02: ' + format_count(total + 2, 'ملف'),
        'الحالة 03: ' + format_count(total + 3, 'سطر'),
        'أقل 04: ' + format_count(total + 4, 'رسالة'),
        'التفاصيل 05: ' + format_count(total + 5, 'مهمة'),
        'التصفية 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_023(entries=None):
    """تقرير حتمي 023 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'رسالة'),
        'التفاصيل 01: ' + format_count(total + 1, 'تنبيه'),
        'الحفظ 02: ' + format_count(total + 2, 'أمر'),
        'التراجع 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_024(entries=None):
    """تقرير حتمي 024 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'أمر'),
        'التفاصيل 01: ' + format_count(total + 1, 'رسالة'),
        'البحث 02: ' + format_count(total + 2, 'دقيقة'),
        'الاسترجاع 03: ' + format_count(total + 3, 'أمر'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'تنبيه'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'أمر'),
        'الإجراء 06: ' + format_count(total + 6, 'رسالة'),
        'الاسترجاع 07: ' + format_count(total + 7, 'تنبيه'),
        'تم 08: ' + format_count(total + 8, 'رسالة'),
        'التفاصيل 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_025(entries=None):
    """تقرير حتمي 025 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'سطر'),
        'المزيد 01: ' + format_count(total + 1, 'مهمة'),
        'البحث 02: ' + format_count(total + 2, 'بطاقة'),
        'المزيد 03: ' + format_count(total + 3, 'مهمة'),
        'العرض 04: ' + format_count(total + 4, 'أمر'),
        'الاسترجاع 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_026(entries=None):
    """تقرير حتمي 026 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'بطاقة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'دقيقة'),
        'البحث 02: ' + format_count(total + 2, 'مهمة'),
        'الإجراء 03: ' + format_count(total + 3, 'مهمة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_props_027(entries=None):
    """تقرير حتمي 027 لمساحة الفاحص — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'أمر'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'أمر'),
        'التصفية 02: ' + format_count(total + 2, 'سطر'),
        'الإجراء 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'InspectorProps00Card', 'InspectorProps01Card', 'InspectorProps02Card', '_report_props_001', '_report_props_002', '_report_props_003', '_report_props_004', '_report_props_005', '_report_props_006', '_report_props_007', '_report_props_008', '_report_props_009', '_report_props_010', '_report_props_011', '_report_props_012', '_report_props_013', '_report_props_014', '_report_props_015', '_report_props_016', '_report_props_017', '_report_props_018', '_report_props_019', '_report_props_020', '_report_props_021', '_report_props_022', '_report_props_023', '_report_props_024', '_report_props_025', '_report_props_026', '_report_props_027']
