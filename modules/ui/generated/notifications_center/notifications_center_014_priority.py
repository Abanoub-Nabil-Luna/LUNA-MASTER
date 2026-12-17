# -*- coding: utf-8 -*-
"""مكونات واجهة مركز التنبيهات — حزمة priority رقم 14.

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
DEFAULTS = {'المسح': 52, 'الترتيب': 97, 'التحديث': 45, 'الملخص': 49, 'الحالة': 11, 'الطي': 73}
LABELS = {'action': 'الحالة', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'تنبيه'}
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


class Notifications_centerPriority00Card(QFrame):
    """بطاقة مركز التنبيهات — priority، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='مركز التنبيهات · priority 14 · المسح'):
        super().__init__(parent)
        self.setObjectName('luna_gen_notifications_center_priority_14_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'priority'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_notifications_center_priority_14_00_header')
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


class Notifications_centerPriority01Card(QFrame):
    """بطاقة مركز التنبيهات — priority، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='مركز التنبيهات · priority 14 · المسح'):
        super().__init__(parent)
        self.setObjectName('luna_gen_notifications_center_priority_14_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'priority'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_notifications_center_priority_14_01_header')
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


class Notifications_centerPriority02Card(QFrame):
    """بطاقة مركز التنبيهات — priority، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='مركز التنبيهات · priority 14 · بانتظار المراجعة'):
        super().__init__(parent)
        self.setObjectName('luna_gen_notifications_center_priority_14_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'priority'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_notifications_center_priority_14_02_header')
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



def _report_priority_001(entries=None):
    """تقرير حتمي 001 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'أمر'),
        'الملخص 01: ' + format_count(total + 1, 'بطاقة'),
        'فشل 02: ' + format_count(total + 2, 'سطر'),
        'الإجراء 03: ' + format_count(total + 3, 'بطاقة'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_002(entries=None):
    """تقرير حتمي 002 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'تنبيه'),
        'الإجراء 01: ' + format_count(total + 1, 'ملف'),
        'الاسترجاع 02: ' + format_count(total + 2, 'دقيقة'),
        'الفرز 03: ' + format_count(total + 3, 'رسالة'),
        'تم 04: ' + format_count(total + 4, 'سطر'),
        'المسح 05: ' + format_count(total + 5, 'رسالة'),
        'المزيد 06: ' + format_count(total + 6, 'ملف'),
        'العرض 07: ' + format_count(total + 7, 'أمر'),
        'التصفية 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_003(entries=None):
    """تقرير حتمي 003 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'ملف'),
        'الفرز 01: ' + format_count(total + 1, 'رسالة'),
        'الإجراء 02: ' + format_count(total + 2, 'سطر'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'مهمة'),
        'البحث 04: ' + format_count(total + 4, 'رسالة'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'رسالة'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'تنبيه'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'سطر'),
        'الإجراء 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_004(entries=None):
    """تقرير حتمي 004 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'رسالة'),
        'الإخفاء 01: ' + format_count(total + 1, 'أمر'),
        'التصفية 02: ' + format_count(total + 2, 'ملف'),
        'الإجراء 03: ' + format_count(total + 3, 'مهمة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_005(entries=None):
    """تقرير حتمي 005 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'مهمة'),
        'تم 01: ' + format_count(total + 1, 'ملف'),
        'الإخفاء 02: ' + format_count(total + 2, 'ملف'),
        'الترتيب 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_006(entries=None):
    """تقرير حتمي 006 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'دقيقة'),
        'التأكيد 01: ' + format_count(total + 1, 'ملف'),
        'الحالة 02: ' + format_count(total + 2, 'مهمة'),
        'التصفية 03: ' + format_count(total + 3, 'بطاقة'),
        'الإخفاء 04: ' + format_count(total + 4, 'دقيقة'),
        'المزيد 05: ' + format_count(total + 5, 'مهمة'),
        'التراجع 06: ' + format_count(total + 6, 'أمر'),
        'المسح 07: ' + format_count(total + 7, 'ملف'),
        'فشل 08: ' + format_count(total + 8, 'مهمة'),
        'التأكيد 09: ' + format_count(total + 9, 'تنبيه'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_007(entries=None):
    """تقرير حتمي 007 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'ملف'),
        'البحث 01: ' + format_count(total + 1, 'دقيقة'),
        'المزيد 02: ' + format_count(total + 2, 'رسالة'),
        'التأكيد 03: ' + format_count(total + 3, 'مهمة'),
        'فشل 04: ' + format_count(total + 4, 'دقيقة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_008(entries=None):
    """تقرير حتمي 008 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'تنبيه'),
        'التفاصيل 01: ' + format_count(total + 1, 'مهمة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'أمر'),
        'التراجع 03: ' + format_count(total + 3, 'مهمة'),
        'التصفية 04: ' + format_count(total + 4, 'أمر'),
        'البحث 05: ' + format_count(total + 5, 'بطاقة'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'أمر'),
        'تم 07: ' + format_count(total + 7, 'ملف'),
        'الفرز 08: ' + format_count(total + 8, 'دقيقة'),
        'التحديث 09: ' + format_count(total + 9, 'أمر'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_009(entries=None):
    """تقرير حتمي 009 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'دقيقة'),
        'التأكيد 01: ' + format_count(total + 1, 'رسالة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'دقيقة'),
        'التوسيع 03: ' + format_count(total + 3, 'تنبيه'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_010(entries=None):
    """تقرير حتمي 010 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'سطر'),
        'الطي 01: ' + format_count(total + 1, 'رسالة'),
        'التوسيع 02: ' + format_count(total + 2, 'رسالة'),
        'البحث 03: ' + format_count(total + 3, 'ملف'),
        'أقل 04: ' + format_count(total + 4, 'رسالة'),
        'التصفية 05: ' + format_count(total + 5, 'مهمة'),
        'التحديث 06: ' + format_count(total + 6, 'تنبيه'),
        'التراجع 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_011(entries=None):
    """تقرير حتمي 011 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'أمر'),
        'الإخفاء 01: ' + format_count(total + 1, 'دقيقة'),
        'أقل 02: ' + format_count(total + 2, 'بطاقة'),
        'التصفية 03: ' + format_count(total + 3, 'ملف'),
        'أقل 04: ' + format_count(total + 4, 'بطاقة'),
        'الحالة 05: ' + format_count(total + 5, 'بطاقة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_012(entries=None):
    """تقرير حتمي 012 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'تنبيه'),
        'الترتيب 01: ' + format_count(total + 1, 'تنبيه'),
        'التوسيع 02: ' + format_count(total + 2, 'سطر'),
        'البحث 03: ' + format_count(total + 3, 'تنبيه'),
        'التأكيد 04: ' + format_count(total + 4, 'رسالة'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'أمر'),
        'التحديث 06: ' + format_count(total + 6, 'سطر'),
        'التفاصيل 07: ' + format_count(total + 7, 'رسالة'),
        'الطي 08: ' + format_count(total + 8, 'بطاقة'),
        'التصفية 09: ' + format_count(total + 9, 'مهمة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_013(entries=None):
    """تقرير حتمي 013 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'رسالة'),
        'التصفية 01: ' + format_count(total + 1, 'بطاقة'),
        'الطي 02: ' + format_count(total + 2, 'بطاقة'),
        'التفاصيل 03: ' + format_count(total + 3, 'سطر'),
        'الملخص 04: ' + format_count(total + 4, 'ملف'),
        'الإجراء 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_014(entries=None):
    """تقرير حتمي 014 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'رسالة'),
        'تم 01: ' + format_count(total + 1, 'رسالة'),
        'التحديث 02: ' + format_count(total + 2, 'أمر'),
        'التوسيع 03: ' + format_count(total + 3, 'أمر'),
        'التراجع 04: ' + format_count(total + 4, 'دقيقة'),
        'فشل 05: ' + format_count(total + 5, 'سطر'),
        'تم 06: ' + format_count(total + 6, 'أمر'),
        'التحديث 07: ' + format_count(total + 7, 'أمر'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_015(entries=None):
    """تقرير حتمي 015 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'مهمة'),
        'البحث 01: ' + format_count(total + 1, 'تنبيه'),
        'الإخفاء 02: ' + format_count(total + 2, 'بطاقة'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'بطاقة'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'أمر'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'بطاقة'),
        'التفاصيل 06: ' + format_count(total + 6, 'مهمة'),
        'العرض 07: ' + format_count(total + 7, 'مهمة'),
        'العرض 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_016(entries=None):
    """تقرير حتمي 016 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'مهمة'),
        'التأكيد 01: ' + format_count(total + 1, 'بطاقة'),
        'التوسيع 02: ' + format_count(total + 2, 'بطاقة'),
        'المزيد 03: ' + format_count(total + 3, 'مهمة'),
        'الترتيب 04: ' + format_count(total + 4, 'تنبيه'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_017(entries=None):
    """تقرير حتمي 017 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'بطاقة'),
        'التراجع 01: ' + format_count(total + 1, 'تنبيه'),
        'التأكيد 02: ' + format_count(total + 2, 'ملف'),
        'المزيد 03: ' + format_count(total + 3, 'مهمة'),
        'التصفية 04: ' + format_count(total + 4, 'ملف'),
        'التوسيع 05: ' + format_count(total + 5, 'رسالة'),
        'الطي 06: ' + format_count(total + 6, 'سطر'),
        'فشل 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_018(entries=None):
    """تقرير حتمي 018 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'رسالة'),
        'الحالة 01: ' + format_count(total + 1, 'بطاقة'),
        'الإجراء 02: ' + format_count(total + 2, 'رسالة'),
        'العرض 03: ' + format_count(total + 3, 'رسالة'),
        'الملخص 04: ' + format_count(total + 4, 'دقيقة'),
        'التراجع 05: ' + format_count(total + 5, 'مهمة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_019(entries=None):
    """تقرير حتمي 019 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'أمر'),
        'أقل 01: ' + format_count(total + 1, 'تنبيه'),
        'فشل 02: ' + format_count(total + 2, 'سطر'),
        'التوسيع 03: ' + format_count(total + 3, 'دقيقة'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_020(entries=None):
    """تقرير حتمي 020 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'أمر'),
        'العرض 01: ' + format_count(total + 1, 'سطر'),
        'الطي 02: ' + format_count(total + 2, 'تنبيه'),
        'الاسترجاع 03: ' + format_count(total + 3, 'تنبيه'),
        'التأكيد 04: ' + format_count(total + 4, 'مهمة'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'أمر'),
        'الإجراء 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_021(entries=None):
    """تقرير حتمي 021 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'سطر'),
        'التحديث 01: ' + format_count(total + 1, 'دقيقة'),
        'التصفية 02: ' + format_count(total + 2, 'ملف'),
        'فشل 03: ' + format_count(total + 3, 'سطر'),
        'التحديث 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_022(entries=None):
    """تقرير حتمي 022 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'رسالة'),
        'المزيد 01: ' + format_count(total + 1, 'تنبيه'),
        'المزيد 02: ' + format_count(total + 2, 'أمر'),
        'الحالة 03: ' + format_count(total + 3, 'رسالة'),
        'التوسيع 04: ' + format_count(total + 4, 'دقيقة'),
        'الترتيب 05: ' + format_count(total + 5, 'رسالة'),
        'الملخص 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_023(entries=None):
    """تقرير حتمي 023 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'سطر'),
        'الاسترجاع 01: ' + format_count(total + 1, 'سطر'),
        'الاسترجاع 02: ' + format_count(total + 2, 'تنبيه'),
        'تم 03: ' + format_count(total + 3, 'سطر'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'بطاقة'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'بطاقة'),
        'الحالة 06: ' + format_count(total + 6, 'مهمة'),
        'الفرز 07: ' + format_count(total + 7, 'بطاقة'),
        'التراجع 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_024(entries=None):
    """تقرير حتمي 024 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'تنبيه'),
        'أقل 01: ' + format_count(total + 1, 'ملف'),
        'تم 02: ' + format_count(total + 2, 'أمر'),
        'الطي 03: ' + format_count(total + 3, 'دقيقة'),
        'التصفية 04: ' + format_count(total + 4, 'تنبيه'),
        'تم 05: ' + format_count(total + 5, 'بطاقة'),
        'الاسترجاع 06: ' + format_count(total + 6, 'رسالة'),
        'فشل 07: ' + format_count(total + 7, 'مهمة'),
        'التراجع 08: ' + format_count(total + 8, 'رسالة'),
        'التراجع 09: ' + format_count(total + 9, 'ملف'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_025(entries=None):
    """تقرير حتمي 025 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'رسالة'),
        'الاسترجاع 01: ' + format_count(total + 1, 'بطاقة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'سطر'),
        'الحفظ 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_026(entries=None):
    """تقرير حتمي 026 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'تنبيه'),
        'التفاصيل 01: ' + format_count(total + 1, 'ملف'),
        'الترتيب 02: ' + format_count(total + 2, 'بطاقة'),
        'أقل 03: ' + format_count(total + 3, 'تنبيه'),
        'المسح 04: ' + format_count(total + 4, 'أمر'),
        'الترتيب 05: ' + format_count(total + 5, 'أمر'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_027(entries=None):
    """تقرير حتمي 027 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'سطر'),
        'الإخفاء 01: ' + format_count(total + 1, 'أمر'),
        'التوسيع 02: ' + format_count(total + 2, 'سطر'),
        'الطي 03: ' + format_count(total + 3, 'تنبيه'),
        'التوسيع 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_priority_028(entries=None):
    """تقرير حتمي 028 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'تنبيه'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'أمر'),
        'الإجراء 02: ' + format_count(total + 2, 'سطر'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'أمر'),
        'التوسيع 04: ' + format_count(total + 4, 'مهمة'),
        'أقل 05: ' + format_count(total + 5, 'تنبيه'),
        'الطي 06: ' + format_count(total + 6, 'رسالة'),
        'الفرز 07: ' + format_count(total + 7, 'أمر'),
        'التراجع 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'Notifications_centerPriority00Card', 'Notifications_centerPriority01Card', 'Notifications_centerPriority02Card', '_report_priority_001', '_report_priority_002', '_report_priority_003', '_report_priority_004', '_report_priority_005', '_report_priority_006', '_report_priority_007', '_report_priority_008', '_report_priority_009', '_report_priority_010', '_report_priority_011', '_report_priority_012', '_report_priority_013', '_report_priority_014', '_report_priority_015', '_report_priority_016', '_report_priority_017', '_report_priority_018', '_report_priority_019', '_report_priority_020', '_report_priority_021', '_report_priority_022', '_report_priority_023', '_report_priority_024', '_report_priority_025', '_report_priority_026', '_report_priority_027', '_report_priority_028']
