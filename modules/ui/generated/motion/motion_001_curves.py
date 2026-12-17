# -*- coding: utf-8 -*-
"""مكونات واجهة الحركة — حزمة curves رقم 01.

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
DEFAULTS = {'العرض': 68, 'بانتظار_المراجعة': 32, 'الترتيب': 84, 'التوسيع': 13, 'الاسترجاع': 42}
LABELS = {'action': 'الحالة', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'دقيقة'}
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


class MotionCurves00Card(QFrame):
    """بطاقة الحركة — curves، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الحركة · curves 01 · الترتيب'):
        super().__init__(parent)
        self.setObjectName('luna_gen_motion_curves_01_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'curves'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_motion_curves_01_00_header')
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


class MotionCurves01Card(QFrame):
    """بطاقة الحركة — curves، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الحركة · curves 01 · التحديث'):
        super().__init__(parent)
        self.setObjectName('luna_gen_motion_curves_01_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'curves'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_motion_curves_01_01_header')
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


class MotionCurves02Card(QFrame):
    """بطاقة الحركة — curves، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الحركة · curves 01 · العرض'):
        super().__init__(parent)
        self.setObjectName('luna_gen_motion_curves_01_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'curves'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_motion_curves_01_02_header')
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



def _report_curves_001(entries=None):
    """تقرير حتمي 001 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'بطاقة'),
        'البحث 01: ' + format_count(total + 1, 'ملف'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'بطاقة'),
        'التأكيد 03: ' + format_count(total + 3, 'بطاقة'),
        'المسح 04: ' + format_count(total + 4, 'سطر'),
        'التأكيد 05: ' + format_count(total + 5, 'سطر'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'تنبيه'),
        'تم 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_002(entries=None):
    """تقرير حتمي 002 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'سطر'),
        'الاسترجاع 01: ' + format_count(total + 1, 'ملف'),
        'التصفية 02: ' + format_count(total + 2, 'رسالة'),
        'الفرز 03: ' + format_count(total + 3, 'سطر'),
        'التصفية 04: ' + format_count(total + 4, 'بطاقة'),
        'الحالة 05: ' + format_count(total + 5, 'مهمة'),
        'الإخفاء 06: ' + format_count(total + 6, 'سطر'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_003(entries=None):
    """تقرير حتمي 003 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'مهمة'),
        'الطي 01: ' + format_count(total + 1, 'تنبيه'),
        'التأكيد 02: ' + format_count(total + 2, 'أمر'),
        'الحفظ 03: ' + format_count(total + 3, 'رسالة'),
        'أقل 04: ' + format_count(total + 4, 'ملف'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_004(entries=None):
    """تقرير حتمي 004 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'دقيقة'),
        'التأكيد 01: ' + format_count(total + 1, 'ملف'),
        'فشل 02: ' + format_count(total + 2, 'رسالة'),
        'تم 03: ' + format_count(total + 3, 'أمر'),
        'الحالة 04: ' + format_count(total + 4, 'مهمة'),
        'فشل 05: ' + format_count(total + 5, 'سطر'),
        'الاسترجاع 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_005(entries=None):
    """تقرير حتمي 005 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'تنبيه'),
        'العرض 01: ' + format_count(total + 1, 'تنبيه'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'سطر'),
        'الترتيب 03: ' + format_count(total + 3, 'مهمة'),
        'الملخص 04: ' + format_count(total + 4, 'دقيقة'),
        'التصفية 05: ' + format_count(total + 5, 'تنبيه'),
        'الفرز 06: ' + format_count(total + 6, 'أمر'),
        'الحفظ 07: ' + format_count(total + 7, 'تنبيه'),
        'التأكيد 08: ' + format_count(total + 8, 'مهمة'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_006(entries=None):
    """تقرير حتمي 006 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'ملف'),
        'الملخص 01: ' + format_count(total + 1, 'تنبيه'),
        'الفرز 02: ' + format_count(total + 2, 'بطاقة'),
        'تم 03: ' + format_count(total + 3, 'تنبيه'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_007(entries=None):
    """تقرير حتمي 007 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'دقيقة'),
        'الحالة 01: ' + format_count(total + 1, 'مهمة'),
        'التفاصيل 02: ' + format_count(total + 2, 'ملف'),
        'التحديث 03: ' + format_count(total + 3, 'أمر'),
        'الإخفاء 04: ' + format_count(total + 4, 'ملف'),
        'الترتيب 05: ' + format_count(total + 5, 'دقيقة'),
        'التحديث 06: ' + format_count(total + 6, 'أمر'),
        'التصفية 07: ' + format_count(total + 7, 'أمر'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_008(entries=None):
    """تقرير حتمي 008 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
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
        'الحفظ 02: ' + format_count(total + 2, 'تنبيه'),
        'التراجع 03: ' + format_count(total + 3, 'تنبيه'),
        'التفاصيل 04: ' + format_count(total + 4, 'مهمة'),
        'الحالة 05: ' + format_count(total + 5, 'بطاقة'),
        'الإجراء 06: ' + format_count(total + 6, 'تنبيه'),
        'الترتيب 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_009(entries=None):
    """تقرير حتمي 009 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'دقيقة'),
        'المزيد 01: ' + format_count(total + 1, 'رسالة'),
        'فشل 02: ' + format_count(total + 2, 'دقيقة'),
        'الحالة 03: ' + format_count(total + 3, 'سطر'),
        'تم 04: ' + format_count(total + 4, 'مهمة'),
        'الملخص 05: ' + format_count(total + 5, 'تنبيه'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_010(entries=None):
    """تقرير حتمي 010 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'رسالة'),
        'الطي 01: ' + format_count(total + 1, 'رسالة'),
        'التحديث 02: ' + format_count(total + 2, 'بطاقة'),
        'التوسيع 03: ' + format_count(total + 3, 'دقيقة'),
        'الإجراء 04: ' + format_count(total + 4, 'بطاقة'),
        'التوسيع 05: ' + format_count(total + 5, 'ملف'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'سطر'),
        'التوسيع 07: ' + format_count(total + 7, 'سطر'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_011(entries=None):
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
        'التوسيع 01: ' + format_count(total + 1, 'بطاقة'),
        'الفرز 02: ' + format_count(total + 2, 'رسالة'),
        'تم 03: ' + format_count(total + 3, 'ملف'),
        'الفرز 04: ' + format_count(total + 4, 'سطر'),
        'أقل 05: ' + format_count(total + 5, 'دقيقة'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'تنبيه'),
        'الإجراء 07: ' + format_count(total + 7, 'تنبيه'),
        'تم 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_012(entries=None):
    """تقرير حتمي 012 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'ملف'),
        'فشل 01: ' + format_count(total + 1, 'ملف'),
        'الترتيب 02: ' + format_count(total + 2, 'مهمة'),
        'تم 03: ' + format_count(total + 3, 'أمر'),
        'الإخفاء 04: ' + format_count(total + 4, 'مهمة'),
        'المزيد 05: ' + format_count(total + 5, 'ملف'),
        'الطي 06: ' + format_count(total + 6, 'رسالة'),
        'البحث 07: ' + format_count(total + 7, 'ملف'),
        'تم 08: ' + format_count(total + 8, 'مهمة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_013(entries=None):
    """تقرير حتمي 013 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'سطر'),
        'الترتيب 01: ' + format_count(total + 1, 'ملف'),
        'العرض 02: ' + format_count(total + 2, 'مهمة'),
        'التصفية 03: ' + format_count(total + 3, 'رسالة'),
        'أقل 04: ' + format_count(total + 4, 'مهمة'),
        'العرض 05: ' + format_count(total + 5, 'دقيقة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_014(entries=None):
    """تقرير حتمي 014 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'سطر'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'ملف'),
        'البحث 02: ' + format_count(total + 2, 'رسالة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'رسالة'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_015(entries=None):
    """تقرير حتمي 015 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'تنبيه'),
        'الطي 01: ' + format_count(total + 1, 'أمر'),
        'البحث 02: ' + format_count(total + 2, 'سطر'),
        'التفاصيل 03: ' + format_count(total + 3, 'مهمة'),
        'الاسترجاع 04: ' + format_count(total + 4, 'دقيقة'),
        'الاسترجاع 05: ' + format_count(total + 5, 'بطاقة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_016(entries=None):
    """تقرير حتمي 016 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'دقيقة'),
        'التفاصيل 01: ' + format_count(total + 1, 'سطر'),
        'البحث 02: ' + format_count(total + 2, 'دقيقة'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'مهمة'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'دقيقة'),
        'التفاصيل 05: ' + format_count(total + 5, 'رسالة'),
        'الحالة 06: ' + format_count(total + 6, 'رسالة'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'بطاقة'),
        'أقل 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_017(entries=None):
    """تقرير حتمي 017 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'أمر'),
        'الطي 01: ' + format_count(total + 1, 'دقيقة'),
        'الفرز 02: ' + format_count(total + 2, 'دقيقة'),
        'الفرز 03: ' + format_count(total + 3, 'مهمة'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_018(entries=None):
    """تقرير حتمي 018 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'مهمة'),
        'العرض 01: ' + format_count(total + 1, 'مهمة'),
        'الحفظ 02: ' + format_count(total + 2, 'بطاقة'),
        'الحالة 03: ' + format_count(total + 3, 'سطر'),
        'المزيد 04: ' + format_count(total + 4, 'بطاقة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_019(entries=None):
    """تقرير حتمي 019 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'تنبيه'),
        'الترتيب 01: ' + format_count(total + 1, 'مهمة'),
        'المزيد 02: ' + format_count(total + 2, 'تنبيه'),
        'الإخفاء 03: ' + format_count(total + 3, 'تنبيه'),
        'المزيد 04: ' + format_count(total + 4, 'بطاقة'),
        'العرض 05: ' + format_count(total + 5, 'رسالة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_020(entries=None):
    """تقرير حتمي 020 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'أمر'),
        'التحديث 01: ' + format_count(total + 1, 'بطاقة'),
        'التأكيد 02: ' + format_count(total + 2, 'دقيقة'),
        'الحالة 03: ' + format_count(total + 3, 'ملف'),
        'الترتيب 04: ' + format_count(total + 4, 'تنبيه'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'بطاقة'),
        'التفاصيل 06: ' + format_count(total + 6, 'أمر'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'تنبيه'),
        'الحفظ 08: ' + format_count(total + 8, 'سطر'),
        'جارٍ التنفيذ 09: ' + format_count(total + 9, 'تنبيه'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_021(entries=None):
    """تقرير حتمي 021 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'ملف'),
        'الفرز 01: ' + format_count(total + 1, 'رسالة'),
        'الإخفاء 02: ' + format_count(total + 2, 'دقيقة'),
        'الاسترجاع 03: ' + format_count(total + 3, 'سطر'),
        'البحث 04: ' + format_count(total + 4, 'بطاقة'),
        'الملخص 05: ' + format_count(total + 5, 'مهمة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_022(entries=None):
    """تقرير حتمي 022 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'تنبيه'),
        'البحث 01: ' + format_count(total + 1, 'سطر'),
        'الإخفاء 02: ' + format_count(total + 2, 'تنبيه'),
        'الإخفاء 03: ' + format_count(total + 3, 'سطر'),
        'الاسترجاع 04: ' + format_count(total + 4, 'رسالة'),
        'البحث 05: ' + format_count(total + 5, 'أمر'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'تنبيه'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_023(entries=None):
    """تقرير حتمي 023 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'أمر'),
        'التحديث 01: ' + format_count(total + 1, 'بطاقة'),
        'تم 02: ' + format_count(total + 2, 'ملف'),
        'العرض 03: ' + format_count(total + 3, 'سطر'),
        'الترتيب 04: ' + format_count(total + 4, 'ملف'),
        'الإجراء 05: ' + format_count(total + 5, 'مهمة'),
        'التفاصيل 06: ' + format_count(total + 6, 'دقيقة'),
        'التصفية 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_024(entries=None):
    """تقرير حتمي 024 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'تنبيه'),
        'التراجع 01: ' + format_count(total + 1, 'أمر'),
        'فشل 02: ' + format_count(total + 2, 'أمر'),
        'التحديث 03: ' + format_count(total + 3, 'بطاقة'),
        'الملخص 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_025(entries=None):
    """تقرير حتمي 025 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'أمر'),
        'التوسيع 01: ' + format_count(total + 1, 'سطر'),
        'التراجع 02: ' + format_count(total + 2, 'سطر'),
        'الفرز 03: ' + format_count(total + 3, 'سطر'),
        'التفاصيل 04: ' + format_count(total + 4, 'مهمة'),
        'الاسترجاع 05: ' + format_count(total + 5, 'رسالة'),
        'التراجع 06: ' + format_count(total + 6, 'بطاقة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_026(entries=None):
    """تقرير حتمي 026 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'سطر'),
        'أقل 01: ' + format_count(total + 1, 'بطاقة'),
        'البحث 02: ' + format_count(total + 2, 'ملف'),
        'التوسيع 03: ' + format_count(total + 3, 'دقيقة'),
        'التراجع 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_027(entries=None):
    """تقرير حتمي 027 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'ملف'),
        'الإجراء 01: ' + format_count(total + 1, 'أمر'),
        'العرض 02: ' + format_count(total + 2, 'رسالة'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'رسالة'),
        'فشل 04: ' + format_count(total + 4, 'تنبيه'),
        'الملخص 05: ' + format_count(total + 5, 'مهمة'),
        'الفرز 06: ' + format_count(total + 6, 'بطاقة'),
        'الحالة 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_curves_028(entries=None):
    """تقرير حتمي 028 لمساحة الحركة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'رسالة'),
        'المسح 01: ' + format_count(total + 1, 'ملف'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'أمر'),
        'أقل 03: ' + format_count(total + 3, 'مهمة'),
        'البحث 04: ' + format_count(total + 4, 'بطاقة'),
        'تم 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'MotionCurves00Card', 'MotionCurves01Card', 'MotionCurves02Card', '_report_curves_001', '_report_curves_002', '_report_curves_003', '_report_curves_004', '_report_curves_005', '_report_curves_006', '_report_curves_007', '_report_curves_008', '_report_curves_009', '_report_curves_010', '_report_curves_011', '_report_curves_012', '_report_curves_013', '_report_curves_014', '_report_curves_015', '_report_curves_016', '_report_curves_017', '_report_curves_018', '_report_curves_019', '_report_curves_020', '_report_curves_021', '_report_curves_022', '_report_curves_023', '_report_curves_024', '_report_curves_025', '_report_curves_026', '_report_curves_027', '_report_curves_028']
