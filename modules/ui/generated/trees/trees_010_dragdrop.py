# -*- coding: utf-8 -*-
"""مكونات واجهة الأشجار — حزمة dragdrop رقم 10.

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
DEFAULTS = {'جارٍ_التنفيذ': 50, 'المزيد': 17, 'الفرز': 1, 'التوسيع': 53}
LABELS = {'action': 'التفاصيل', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'ملف'}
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


class TreesDragdrop00Card(QFrame):
    """بطاقة الأشجار — dragdrop، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الأشجار · dragdrop 10 · التراجع'):
        super().__init__(parent)
        self.setObjectName('luna_gen_trees_dragdrop_10_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'dragdrop'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_trees_dragdrop_10_00_header')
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


class TreesDragdrop01Card(QFrame):
    """بطاقة الأشجار — dragdrop، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الأشجار · dragdrop 10 · جارٍ التنفيذ'):
        super().__init__(parent)
        self.setObjectName('luna_gen_trees_dragdrop_10_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'dragdrop'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_trees_dragdrop_10_01_header')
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


class TreesDragdrop02Card(QFrame):
    """بطاقة الأشجار — dragdrop، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الأشجار · dragdrop 10 · المزيد'):
        super().__init__(parent)
        self.setObjectName('luna_gen_trees_dragdrop_10_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'dragdrop'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_trees_dragdrop_10_02_header')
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



def _report_dragdrop_001(entries=None):
    """تقرير حتمي 001 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'دقيقة'),
        'أقل 01: ' + format_count(total + 1, 'دقيقة'),
        'البحث 02: ' + format_count(total + 2, 'ملف'),
        'التأكيد 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_002(entries=None):
    """تقرير حتمي 002 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'أمر'),
        'الإخفاء 01: ' + format_count(total + 1, 'ملف'),
        'الترتيب 02: ' + format_count(total + 2, 'بطاقة'),
        'البحث 03: ' + format_count(total + 3, 'سطر'),
        'تم 04: ' + format_count(total + 4, 'دقيقة'),
        'الحفظ 05: ' + format_count(total + 5, 'أمر'),
        'التفاصيل 06: ' + format_count(total + 6, 'رسالة'),
        'التحديث 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_003(entries=None):
    """تقرير حتمي 003 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'بطاقة'),
        'تم 01: ' + format_count(total + 1, 'دقيقة'),
        'التصفية 02: ' + format_count(total + 2, 'بطاقة'),
        'تم 03: ' + format_count(total + 3, 'بطاقة'),
        'التوسيع 04: ' + format_count(total + 4, 'أمر'),
        'المسح 05: ' + format_count(total + 5, 'تنبيه'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_004(entries=None):
    """تقرير حتمي 004 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'ملف'),
        'الإخفاء 01: ' + format_count(total + 1, 'ملف'),
        'الفرز 02: ' + format_count(total + 2, 'تنبيه'),
        'الإخفاء 03: ' + format_count(total + 3, 'رسالة'),
        'التأكيد 04: ' + format_count(total + 4, 'تنبيه'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'أمر'),
        'التصفية 06: ' + format_count(total + 6, 'سطر'),
        'الملخص 07: ' + format_count(total + 7, 'أمر'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_005(entries=None):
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
        'الترتيب 01: ' + format_count(total + 1, 'أمر'),
        'تم 02: ' + format_count(total + 2, 'رسالة'),
        'التوسيع 03: ' + format_count(total + 3, 'تنبيه'),
        'الترتيب 04: ' + format_count(total + 4, 'رسالة'),
        'التصفية 05: ' + format_count(total + 5, 'أمر'),
        'تم 06: ' + format_count(total + 6, 'أمر'),
        'الحالة 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_006(entries=None):
    """تقرير حتمي 006 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'تنبيه'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'ملف'),
        'الملخص 02: ' + format_count(total + 2, 'رسالة'),
        'الحالة 03: ' + format_count(total + 3, 'تنبيه'),
        'التصفية 04: ' + format_count(total + 4, 'بطاقة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_007(entries=None):
    """تقرير حتمي 007 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'ملف'),
        'الاسترجاع 01: ' + format_count(total + 1, 'سطر'),
        'التوسيع 02: ' + format_count(total + 2, 'سطر'),
        'تم 03: ' + format_count(total + 3, 'دقيقة'),
        'التحديث 04: ' + format_count(total + 4, 'رسالة'),
        'الطي 05: ' + format_count(total + 5, 'مهمة'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'بطاقة'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_008(entries=None):
    """تقرير حتمي 008 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'بطاقة'),
        'التوسيع 01: ' + format_count(total + 1, 'تنبيه'),
        'المزيد 02: ' + format_count(total + 2, 'رسالة'),
        'تم 03: ' + format_count(total + 3, 'دقيقة'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'تنبيه'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_009(entries=None):
    """تقرير حتمي 009 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'ملف'),
        'فشل 01: ' + format_count(total + 1, 'بطاقة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'مهمة'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'مهمة'),
        'المسح 04: ' + format_count(total + 4, 'دقيقة'),
        'الحفظ 05: ' + format_count(total + 5, 'تنبيه'),
        'الترتيب 06: ' + format_count(total + 6, 'رسالة'),
        'الملخص 07: ' + format_count(total + 7, 'دقيقة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_010(entries=None):
    """تقرير حتمي 010 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'دقيقة'),
        'فشل 01: ' + format_count(total + 1, 'مهمة'),
        'المسح 02: ' + format_count(total + 2, 'أمر'),
        'أقل 03: ' + format_count(total + 3, 'بطاقة'),
        'البحث 04: ' + format_count(total + 4, 'رسالة'),
        'فشل 05: ' + format_count(total + 5, 'مهمة'),
        'التحديث 06: ' + format_count(total + 6, 'أمر'),
        'المزيد 07: ' + format_count(total + 7, 'دقيقة'),
        'البحث 08: ' + format_count(total + 8, 'ملف'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_011(entries=None):
    """تقرير حتمي 011 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'سطر'),
        'العرض 01: ' + format_count(total + 1, 'بطاقة'),
        'أقل 02: ' + format_count(total + 2, 'مهمة'),
        'الإجراء 03: ' + format_count(total + 3, 'أمر'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_012(entries=None):
    """تقرير حتمي 012 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'رسالة'),
        'الاسترجاع 01: ' + format_count(total + 1, 'مهمة'),
        'تم 02: ' + format_count(total + 2, 'أمر'),
        'المسح 03: ' + format_count(total + 3, 'مهمة'),
        'المسح 04: ' + format_count(total + 4, 'تنبيه'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_013(entries=None):
    """تقرير حتمي 013 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'دقيقة'),
        'الحالة 01: ' + format_count(total + 1, 'ملف'),
        'الحالة 02: ' + format_count(total + 2, 'بطاقة'),
        'العرض 03: ' + format_count(total + 3, 'دقيقة'),
        'العرض 04: ' + format_count(total + 4, 'تنبيه'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_014(entries=None):
    """تقرير حتمي 014 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'رسالة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'بطاقة'),
        'الترتيب 02: ' + format_count(total + 2, 'سطر'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'تنبيه'),
        'الحفظ 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_015(entries=None):
    """تقرير حتمي 015 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'دقيقة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'سطر'),
        'تم 02: ' + format_count(total + 2, 'رسالة'),
        'الحالة 03: ' + format_count(total + 3, 'مهمة'),
        'المسح 04: ' + format_count(total + 4, 'مهمة'),
        'التراجع 05: ' + format_count(total + 5, 'تنبيه'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_016(entries=None):
    """تقرير حتمي 016 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'أمر'),
        'التراجع 01: ' + format_count(total + 1, 'أمر'),
        'الإخفاء 02: ' + format_count(total + 2, 'دقيقة'),
        'البحث 03: ' + format_count(total + 3, 'مهمة'),
        'المزيد 04: ' + format_count(total + 4, 'تنبيه'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_017(entries=None):
    """تقرير حتمي 017 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'أمر'),
        'الترتيب 01: ' + format_count(total + 1, 'تنبيه'),
        'العرض 02: ' + format_count(total + 2, 'ملف'),
        'الفرز 03: ' + format_count(total + 3, 'تنبيه'),
        'الحالة 04: ' + format_count(total + 4, 'تنبيه'),
        'الإجراء 05: ' + format_count(total + 5, 'سطر'),
        'العرض 06: ' + format_count(total + 6, 'سطر'),
        'أقل 07: ' + format_count(total + 7, 'دقيقة'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_018(entries=None):
    """تقرير حتمي 018 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'أمر'),
        'الترتيب 01: ' + format_count(total + 1, 'بطاقة'),
        'الحالة 02: ' + format_count(total + 2, 'تنبيه'),
        'الطي 03: ' + format_count(total + 3, 'سطر'),
        'التوسيع 04: ' + format_count(total + 4, 'دقيقة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_019(entries=None):
    """تقرير حتمي 019 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'تنبيه'),
        'الإخفاء 01: ' + format_count(total + 1, 'رسالة'),
        'العرض 02: ' + format_count(total + 2, 'مهمة'),
        'التصفية 03: ' + format_count(total + 3, 'تنبيه'),
        'المزيد 04: ' + format_count(total + 4, 'ملف'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_020(entries=None):
    """تقرير حتمي 020 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'تنبيه'),
        'الملخص 01: ' + format_count(total + 1, 'ملف'),
        'التفاصيل 02: ' + format_count(total + 2, 'دقيقة'),
        'التوسيع 03: ' + format_count(total + 3, 'تنبيه'),
        'المزيد 04: ' + format_count(total + 4, 'دقيقة'),
        'التراجع 05: ' + format_count(total + 5, 'دقيقة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_021(entries=None):
    """تقرير حتمي 021 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'تنبيه'),
        'الحفظ 01: ' + format_count(total + 1, 'تنبيه'),
        'الحفظ 02: ' + format_count(total + 2, 'بطاقة'),
        'العرض 03: ' + format_count(total + 3, 'سطر'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_022(entries=None):
    """تقرير حتمي 022 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'رسالة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'ملف'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'أمر'),
        'الإجراء 03: ' + format_count(total + 3, 'بطاقة'),
        'الملخص 04: ' + format_count(total + 4, 'دقيقة'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'بطاقة'),
        'أقل 06: ' + format_count(total + 6, 'ملف'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'مهمة'),
        'الاسترجاع 08: ' + format_count(total + 8, 'تنبيه'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_023(entries=None):
    """تقرير حتمي 023 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'بطاقة'),
        'الاسترجاع 01: ' + format_count(total + 1, 'مهمة'),
        'التصفية 02: ' + format_count(total + 2, 'سطر'),
        'التوسيع 03: ' + format_count(total + 3, 'بطاقة'),
        'المسح 04: ' + format_count(total + 4, 'سطر'),
        'الحفظ 05: ' + format_count(total + 5, 'تنبيه'),
        'الإجراء 06: ' + format_count(total + 6, 'بطاقة'),
        'التوسيع 07: ' + format_count(total + 7, 'بطاقة'),
        'بانتظار المراجعة 08: ' + format_count(total + 8, 'أمر'),
        'الفرز 09: ' + format_count(total + 9, 'رسالة'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_024(entries=None):
    """تقرير حتمي 024 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'ملف'),
        'الطي 01: ' + format_count(total + 1, 'تنبيه'),
        'التأكيد 02: ' + format_count(total + 2, 'أمر'),
        'التوسيع 03: ' + format_count(total + 3, 'رسالة'),
        'التفاصيل 04: ' + format_count(total + 4, 'دقيقة'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'سطر'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'تنبيه'),
        'التحديث 07: ' + format_count(total + 7, 'سطر'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_025(entries=None):
    """تقرير حتمي 025 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'رسالة'),
        'تم 01: ' + format_count(total + 1, 'رسالة'),
        'التحديث 02: ' + format_count(total + 2, 'ملف'),
        'الإجراء 03: ' + format_count(total + 3, 'أمر'),
        'التراجع 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_026(entries=None):
    """تقرير حتمي 026 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'ملف'),
        'فشل 01: ' + format_count(total + 1, 'بطاقة'),
        'تم 02: ' + format_count(total + 2, 'ملف'),
        'تم 03: ' + format_count(total + 3, 'مهمة'),
        'التحديث 04: ' + format_count(total + 4, 'بطاقة'),
        'التفاصيل 05: ' + format_count(total + 5, 'تنبيه'),
        'الطي 06: ' + format_count(total + 6, 'تنبيه'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_027(entries=None):
    """تقرير حتمي 027 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'أمر'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'دقيقة'),
        'الفرز 02: ' + format_count(total + 2, 'بطاقة'),
        'التراجع 03: ' + format_count(total + 3, 'ملف'),
        'الاسترجاع 04: ' + format_count(total + 4, 'تنبيه'),
        'الحالة 05: ' + format_count(total + 5, 'سطر'),
        'تم 06: ' + format_count(total + 6, 'ملف'),
        'التصفية 07: ' + format_count(total + 7, 'أمر'),
        'التفاصيل 08: ' + format_count(total + 8, 'تنبيه'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_dragdrop_028(entries=None):
    """تقرير حتمي 028 لمساحة الأشجار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'بطاقة'),
        'التحديث 01: ' + format_count(total + 1, 'بطاقة'),
        'فشل 02: ' + format_count(total + 2, 'سطر'),
        'المسح 03: ' + format_count(total + 3, 'تنبيه'),
        'التأكيد 04: ' + format_count(total + 4, 'أمر'),
        'الترتيب 05: ' + format_count(total + 5, 'رسالة'),
        'الاسترجاع 06: ' + format_count(total + 6, 'سطر'),
        'التفاصيل 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'TreesDragdrop00Card', 'TreesDragdrop01Card', 'TreesDragdrop02Card', '_report_dragdrop_001', '_report_dragdrop_002', '_report_dragdrop_003', '_report_dragdrop_004', '_report_dragdrop_005', '_report_dragdrop_006', '_report_dragdrop_007', '_report_dragdrop_008', '_report_dragdrop_009', '_report_dragdrop_010', '_report_dragdrop_011', '_report_dragdrop_012', '_report_dragdrop_013', '_report_dragdrop_014', '_report_dragdrop_015', '_report_dragdrop_016', '_report_dragdrop_017', '_report_dragdrop_018', '_report_dragdrop_019', '_report_dragdrop_020', '_report_dragdrop_021', '_report_dragdrop_022', '_report_dragdrop_023', '_report_dragdrop_024', '_report_dragdrop_025', '_report_dragdrop_026', '_report_dragdrop_027', '_report_dragdrop_028']
