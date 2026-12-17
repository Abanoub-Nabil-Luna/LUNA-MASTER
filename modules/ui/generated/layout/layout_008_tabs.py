# -*- coding: utf-8 -*-
"""مكونات واجهة التخطيط — حزمة tabs رقم 08.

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
DEFAULTS = {'التأكيد': 89, 'التصفية': 2, 'الاسترجاع': 51, 'تم': 96}
LABELS = {'action': 'الترتيب', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'تنبيه'}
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


class LayoutTabs00Card(QFrame):
    """بطاقة التخطيط — tabs، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التخطيط · tabs 08 · الاسترجاع'):
        super().__init__(parent)
        self.setObjectName('luna_gen_layout_tabs_08_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'tabs'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_layout_tabs_08_00_header')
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


class LayoutTabs01Card(QFrame):
    """بطاقة التخطيط — tabs، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التخطيط · tabs 08 · الإجراء'):
        super().__init__(parent)
        self.setObjectName('luna_gen_layout_tabs_08_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'tabs'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_layout_tabs_08_01_header')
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


class LayoutTabs02Card(QFrame):
    """بطاقة التخطيط — tabs، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التخطيط · tabs 08 · الترتيب'):
        super().__init__(parent)
        self.setObjectName('luna_gen_layout_tabs_08_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'tabs'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_layout_tabs_08_02_header')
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



def _report_tabs_001(entries=None):
    """تقرير حتمي 001 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'دقيقة'),
        'فشل 01: ' + format_count(total + 1, 'ملف'),
        'الحالة 02: ' + format_count(total + 2, 'مهمة'),
        'البحث 03: ' + format_count(total + 3, 'سطر'),
        'المسح 04: ' + format_count(total + 4, 'رسالة'),
        'الحفظ 05: ' + format_count(total + 5, 'بطاقة'),
        'أقل 06: ' + format_count(total + 6, 'تنبيه'),
        'التحديث 07: ' + format_count(total + 7, 'بطاقة'),
        'العرض 08: ' + format_count(total + 8, 'تنبيه'),
        'الفرز 09: ' + format_count(total + 9, 'تنبيه'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_002(entries=None):
    """تقرير حتمي 002 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'أمر'),
        'المسح 01: ' + format_count(total + 1, 'بطاقة'),
        'تم 02: ' + format_count(total + 2, 'رسالة'),
        'الترتيب 03: ' + format_count(total + 3, 'بطاقة'),
        'الاسترجاع 04: ' + format_count(total + 4, 'مهمة'),
        'الإخفاء 05: ' + format_count(total + 5, 'دقيقة'),
        'الإجراء 06: ' + format_count(total + 6, 'مهمة'),
        'الاسترجاع 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_003(entries=None):
    """تقرير حتمي 003 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'مهمة'),
        'الفرز 01: ' + format_count(total + 1, 'بطاقة'),
        'التوسيع 02: ' + format_count(total + 2, 'ملف'),
        'البحث 03: ' + format_count(total + 3, 'رسالة'),
        'التوسيع 04: ' + format_count(total + 4, 'رسالة'),
        'البحث 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_004(entries=None):
    """تقرير حتمي 004 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'أمر'),
        'الحفظ 01: ' + format_count(total + 1, 'أمر'),
        'الاسترجاع 02: ' + format_count(total + 2, 'أمر'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'سطر'),
        'الإجراء 04: ' + format_count(total + 4, 'بطاقة'),
        'فشل 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_005(entries=None):
    """تقرير حتمي 005 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'رسالة'),
        'الطي 01: ' + format_count(total + 1, 'تنبيه'),
        'البحث 02: ' + format_count(total + 2, 'دقيقة'),
        'الترتيب 03: ' + format_count(total + 3, 'مهمة'),
        'المسح 04: ' + format_count(total + 4, 'سطر'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_006(entries=None):
    """تقرير حتمي 006 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'دقيقة'),
        'الترتيب 01: ' + format_count(total + 1, 'دقيقة'),
        'تم 02: ' + format_count(total + 2, 'سطر'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'سطر'),
        'التأكيد 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_007(entries=None):
    """تقرير حتمي 007 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'سطر'),
        'التأكيد 01: ' + format_count(total + 1, 'تنبيه'),
        'التوسيع 02: ' + format_count(total + 2, 'بطاقة'),
        'تم 03: ' + format_count(total + 3, 'مهمة'),
        'تم 04: ' + format_count(total + 4, 'دقيقة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_008(entries=None):
    """تقرير حتمي 008 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'رسالة'),
        'التحديث 01: ' + format_count(total + 1, 'بطاقة'),
        'التحديث 02: ' + format_count(total + 2, 'بطاقة'),
        'التوسيع 03: ' + format_count(total + 3, 'أمر'),
        'التفاصيل 04: ' + format_count(total + 4, 'ملف'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_009(entries=None):
    """تقرير حتمي 009 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'تنبيه'),
        'فشل 01: ' + format_count(total + 1, 'أمر'),
        'أقل 02: ' + format_count(total + 2, 'ملف'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'سطر'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_010(entries=None):
    """تقرير حتمي 010 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'مهمة'),
        'الترتيب 01: ' + format_count(total + 1, 'تنبيه'),
        'الترتيب 02: ' + format_count(total + 2, 'مهمة'),
        'الترتيب 03: ' + format_count(total + 3, 'بطاقة'),
        'الاسترجاع 04: ' + format_count(total + 4, 'ملف'),
        'الاسترجاع 05: ' + format_count(total + 5, 'ملف'),
        'الاسترجاع 06: ' + format_count(total + 6, 'رسالة'),
        'الحالة 07: ' + format_count(total + 7, 'ملف'),
        'البحث 08: ' + format_count(total + 8, 'تنبيه'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_011(entries=None):
    """تقرير حتمي 011 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'تنبيه'),
        'أقل 01: ' + format_count(total + 1, 'رسالة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'ملف'),
        'الفرز 03: ' + format_count(total + 3, 'بطاقة'),
        'التصفية 04: ' + format_count(total + 4, 'رسالة'),
        'تم 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_012(entries=None):
    """تقرير حتمي 012 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'مهمة'),
        'المزيد 01: ' + format_count(total + 1, 'رسالة'),
        'التوسيع 02: ' + format_count(total + 2, 'دقيقة'),
        'المسح 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_013(entries=None):
    """تقرير حتمي 013 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'تنبيه'),
        'الإخفاء 01: ' + format_count(total + 1, 'مهمة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'تنبيه'),
        'التأكيد 03: ' + format_count(total + 3, 'بطاقة'),
        'التفاصيل 04: ' + format_count(total + 4, 'رسالة'),
        'الإخفاء 05: ' + format_count(total + 5, 'دقيقة'),
        'التأكيد 06: ' + format_count(total + 6, 'سطر'),
        'الملخص 07: ' + format_count(total + 7, 'تنبيه'),
        'الملخص 08: ' + format_count(total + 8, 'مهمة'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_014(entries=None):
    """تقرير حتمي 014 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'دقيقة'),
        'التراجع 01: ' + format_count(total + 1, 'ملف'),
        'المزيد 02: ' + format_count(total + 2, 'أمر'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'سطر'),
        'تم 04: ' + format_count(total + 4, 'رسالة'),
        'الفرز 05: ' + format_count(total + 5, 'بطاقة'),
        'التحديث 06: ' + format_count(total + 6, 'تنبيه'),
        'التوسيع 07: ' + format_count(total + 7, 'رسالة'),
        'جارٍ التنفيذ 08: ' + format_count(total + 8, 'رسالة'),
        'التصفية 09: ' + format_count(total + 9, 'تنبيه'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_015(entries=None):
    """تقرير حتمي 015 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'تنبيه'),
        'الإخفاء 01: ' + format_count(total + 1, 'تنبيه'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'دقيقة'),
        'الملخص 03: ' + format_count(total + 3, 'مهمة'),
        'الاسترجاع 04: ' + format_count(total + 4, 'مهمة'),
        'العرض 05: ' + format_count(total + 5, 'تنبيه'),
        'التوسيع 06: ' + format_count(total + 6, 'رسالة'),
        'تم 07: ' + format_count(total + 7, 'مهمة'),
        'العرض 08: ' + format_count(total + 8, 'مهمة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_016(entries=None):
    """تقرير حتمي 016 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'تنبيه'),
        'التوسيع 01: ' + format_count(total + 1, 'ملف'),
        'العرض 02: ' + format_count(total + 2, 'رسالة'),
        'تم 03: ' + format_count(total + 3, 'رسالة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_017(entries=None):
    """تقرير حتمي 017 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'رسالة'),
        'التوسيع 01: ' + format_count(total + 1, 'مهمة'),
        'الإخفاء 02: ' + format_count(total + 2, 'رسالة'),
        'أقل 03: ' + format_count(total + 3, 'رسالة'),
        'العرض 04: ' + format_count(total + 4, 'ملف'),
        'الحفظ 05: ' + format_count(total + 5, 'دقيقة'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'مهمة'),
        'الإجراء 07: ' + format_count(total + 7, 'تنبيه'),
        'التحديث 08: ' + format_count(total + 8, 'سطر'),
        'فشل 09: ' + format_count(total + 9, 'بطاقة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_018(entries=None):
    """تقرير حتمي 018 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'مهمة'),
        'الترتيب 01: ' + format_count(total + 1, 'بطاقة'),
        'البحث 02: ' + format_count(total + 2, 'بطاقة'),
        'الحالة 03: ' + format_count(total + 3, 'بطاقة'),
        'البحث 04: ' + format_count(total + 4, 'ملف'),
        'العرض 05: ' + format_count(total + 5, 'سطر'),
        'التأكيد 06: ' + format_count(total + 6, 'تنبيه'),
        'التفاصيل 07: ' + format_count(total + 7, 'أمر'),
        'الحفظ 08: ' + format_count(total + 8, 'أمر'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_019(entries=None):
    """تقرير حتمي 019 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'دقيقة'),
        'الترتيب 01: ' + format_count(total + 1, 'بطاقة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'ملف'),
        'التأكيد 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_020(entries=None):
    """تقرير حتمي 020 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'رسالة'),
        'الاسترجاع 01: ' + format_count(total + 1, 'ملف'),
        'التراجع 02: ' + format_count(total + 2, 'دقيقة'),
        'العرض 03: ' + format_count(total + 3, 'بطاقة'),
        'الملخص 04: ' + format_count(total + 4, 'بطاقة'),
        'المسح 05: ' + format_count(total + 5, 'مهمة'),
        'فشل 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_021(entries=None):
    """تقرير حتمي 021 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'سطر'),
        'أقل 01: ' + format_count(total + 1, 'بطاقة'),
        'الملخص 02: ' + format_count(total + 2, 'رسالة'),
        'الترتيب 03: ' + format_count(total + 3, 'تنبيه'),
        'التحديث 04: ' + format_count(total + 4, 'دقيقة'),
        'فشل 05: ' + format_count(total + 5, 'أمر'),
        'الإخفاء 06: ' + format_count(total + 6, 'أمر'),
        'الحالة 07: ' + format_count(total + 7, 'دقيقة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_022(entries=None):
    """تقرير حتمي 022 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'بطاقة'),
        'المزيد 01: ' + format_count(total + 1, 'سطر'),
        'العرض 02: ' + format_count(total + 2, 'أمر'),
        'التراجع 03: ' + format_count(total + 3, 'تنبيه'),
        'المسح 04: ' + format_count(total + 4, 'أمر'),
        'العرض 05: ' + format_count(total + 5, 'تنبيه'),
        'فشل 06: ' + format_count(total + 6, 'ملف'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_023(entries=None):
    """تقرير حتمي 023 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'ملف'),
        'أقل 01: ' + format_count(total + 1, 'رسالة'),
        'البحث 02: ' + format_count(total + 2, 'بطاقة'),
        'الحالة 03: ' + format_count(total + 3, 'أمر'),
        'الطي 04: ' + format_count(total + 4, 'سطر'),
        'تم 05: ' + format_count(total + 5, 'رسالة'),
        'التفاصيل 06: ' + format_count(total + 6, 'ملف'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_024(entries=None):
    """تقرير حتمي 024 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'سطر'),
        'الإخفاء 01: ' + format_count(total + 1, 'بطاقة'),
        'البحث 02: ' + format_count(total + 2, 'سطر'),
        'الفرز 03: ' + format_count(total + 3, 'تنبيه'),
        'أقل 04: ' + format_count(total + 4, 'ملف'),
        'الإخفاء 05: ' + format_count(total + 5, 'رسالة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_025(entries=None):
    """تقرير حتمي 025 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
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
        'التأكيد 02: ' + format_count(total + 2, 'بطاقة'),
        'الحالة 03: ' + format_count(total + 3, 'أمر'),
        'الإجراء 04: ' + format_count(total + 4, 'رسالة'),
        'الإجراء 05: ' + format_count(total + 5, 'رسالة'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'ملف'),
        'الفرز 07: ' + format_count(total + 7, 'ملف'),
        'البحث 08: ' + format_count(total + 8, 'مهمة'),
        'الطي 09: ' + format_count(total + 9, 'دقيقة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_026(entries=None):
    """تقرير حتمي 026 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'ملف'),
        'الحفظ 01: ' + format_count(total + 1, 'رسالة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'دقيقة'),
        'فشل 03: ' + format_count(total + 3, 'تنبيه'),
        'التصفية 04: ' + format_count(total + 4, 'رسالة'),
        'الإخفاء 05: ' + format_count(total + 5, 'رسالة'),
        'التصفية 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_027(entries=None):
    """تقرير حتمي 027 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'سطر'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'تنبيه'),
        'الترتيب 02: ' + format_count(total + 2, 'رسالة'),
        'أقل 03: ' + format_count(total + 3, 'ملف'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tabs_028(entries=None):
    """تقرير حتمي 028 لمساحة التخطيط — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'أمر'),
        'الحالة 01: ' + format_count(total + 1, 'رسالة'),
        'الحالة 02: ' + format_count(total + 2, 'رسالة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'دقيقة'),
        'البحث 04: ' + format_count(total + 4, 'أمر'),
        'التحديث 05: ' + format_count(total + 5, 'ملف'),
        'الإجراء 06: ' + format_count(total + 6, 'بطاقة'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'بطاقة'),
        'بانتظار المراجعة 08: ' + format_count(total + 8, 'بطاقة'),
        'بانتظار المراجعة 09: ' + format_count(total + 9, 'رسالة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'LayoutTabs00Card', 'LayoutTabs01Card', 'LayoutTabs02Card', '_report_tabs_001', '_report_tabs_002', '_report_tabs_003', '_report_tabs_004', '_report_tabs_005', '_report_tabs_006', '_report_tabs_007', '_report_tabs_008', '_report_tabs_009', '_report_tabs_010', '_report_tabs_011', '_report_tabs_012', '_report_tabs_013', '_report_tabs_014', '_report_tabs_015', '_report_tabs_016', '_report_tabs_017', '_report_tabs_018', '_report_tabs_019', '_report_tabs_020', '_report_tabs_021', '_report_tabs_022', '_report_tabs_023', '_report_tabs_024', '_report_tabs_025', '_report_tabs_026', '_report_tabs_027', '_report_tabs_028']
