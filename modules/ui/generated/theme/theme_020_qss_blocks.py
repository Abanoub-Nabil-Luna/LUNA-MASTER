# -*- coding: utf-8 -*-
"""مكونات واجهة السمة — حزمة qss_blocks رقم 20.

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
DEFAULTS = {'الترتيب': 7, 'التحديث': 75, 'الفرز': 1, 'جارٍ_التنفيذ': 79}
LABELS = {'action': 'الحالة', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'ملف'}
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


class ThemeQssblocks00Card(QFrame):
    """بطاقة السمة — qss_blocks، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='السمة · qss_blocks 20 · العرض'):
        super().__init__(parent)
        self.setObjectName('luna_gen_theme_qss_blocks_20_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'qss_blocks'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_theme_qss_blocks_20_00_header')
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


class ThemeQssblocks01Card(QFrame):
    """بطاقة السمة — qss_blocks، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='السمة · qss_blocks 20 · العرض'):
        super().__init__(parent)
        self.setObjectName('luna_gen_theme_qss_blocks_20_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'qss_blocks'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_theme_qss_blocks_20_01_header')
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


class ThemeQssblocks02Card(QFrame):
    """بطاقة السمة — qss_blocks، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='السمة · qss_blocks 20 · الحالة'):
        super().__init__(parent)
        self.setObjectName('luna_gen_theme_qss_blocks_20_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'qss_blocks'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_theme_qss_blocks_20_02_header')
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



def _report_qssblocks_001(entries=None):
    """تقرير حتمي 001 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'ملف'),
        'التحديث 01: ' + format_count(total + 1, 'أمر'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'تنبيه'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'سطر'),
        'التأكيد 04: ' + format_count(total + 4, 'تنبيه'),
        'الطي 05: ' + format_count(total + 5, 'تنبيه'),
        'التأكيد 06: ' + format_count(total + 6, 'تنبيه'),
        'الملخص 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_002(entries=None):
    """تقرير حتمي 002 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'رسالة'),
        'المسح 01: ' + format_count(total + 1, 'رسالة'),
        'الطي 02: ' + format_count(total + 2, 'سطر'),
        'العرض 03: ' + format_count(total + 3, 'ملف'),
        'الإخفاء 04: ' + format_count(total + 4, 'مهمة'),
        'الحفظ 05: ' + format_count(total + 5, 'تنبيه'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_003(entries=None):
    """تقرير حتمي 003 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'بطاقة'),
        'التأكيد 01: ' + format_count(total + 1, 'أمر'),
        'الحالة 02: ' + format_count(total + 2, 'تنبيه'),
        'التراجع 03: ' + format_count(total + 3, 'دقيقة'),
        'الحالة 04: ' + format_count(total + 4, 'مهمة'),
        'التراجع 05: ' + format_count(total + 5, 'بطاقة'),
        'الفرز 06: ' + format_count(total + 6, 'سطر'),
        'التفاصيل 07: ' + format_count(total + 7, 'دقيقة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_004(entries=None):
    """تقرير حتمي 004 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'سطر'),
        'التحديث 01: ' + format_count(total + 1, 'رسالة'),
        'التفاصيل 02: ' + format_count(total + 2, 'ملف'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'تنبيه'),
        'المزيد 04: ' + format_count(total + 4, 'ملف'),
        'المزيد 05: ' + format_count(total + 5, 'بطاقة'),
        'الإخفاء 06: ' + format_count(total + 6, 'أمر'),
        'الإخفاء 07: ' + format_count(total + 7, 'بطاقة'),
        'العرض 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_005(entries=None):
    """تقرير حتمي 005 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'سطر'),
        'البحث 01: ' + format_count(total + 1, 'بطاقة'),
        'الحفظ 02: ' + format_count(total + 2, 'بطاقة'),
        'الحفظ 03: ' + format_count(total + 3, 'سطر'),
        'الإجراء 04: ' + format_count(total + 4, 'تنبيه'),
        'تم 05: ' + format_count(total + 5, 'بطاقة'),
        'التصفية 06: ' + format_count(total + 6, 'مهمة'),
        'الطي 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_006(entries=None):
    """تقرير حتمي 006 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'دقيقة'),
        'الإجراء 01: ' + format_count(total + 1, 'بطاقة'),
        'الإخفاء 02: ' + format_count(total + 2, 'سطر'),
        'الفرز 03: ' + format_count(total + 3, 'ملف'),
        'البحث 04: ' + format_count(total + 4, 'دقيقة'),
        'الإخفاء 05: ' + format_count(total + 5, 'أمر'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_007(entries=None):
    """تقرير حتمي 007 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'رسالة'),
        'البحث 01: ' + format_count(total + 1, 'دقيقة'),
        'العرض 02: ' + format_count(total + 2, 'دقيقة'),
        'التأكيد 03: ' + format_count(total + 3, 'ملف'),
        'البحث 04: ' + format_count(total + 4, 'سطر'),
        'تم 05: ' + format_count(total + 5, 'تنبيه'),
        'الفرز 06: ' + format_count(total + 6, 'سطر'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'سطر'),
        'العرض 08: ' + format_count(total + 8, 'أمر'),
        'المسح 09: ' + format_count(total + 9, 'مهمة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_008(entries=None):
    """تقرير حتمي 008 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'بطاقة'),
        'المزيد 01: ' + format_count(total + 1, 'أمر'),
        'التحديث 02: ' + format_count(total + 2, 'ملف'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'سطر'),
        'التفاصيل 04: ' + format_count(total + 4, 'رسالة'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'دقيقة'),
        'الفرز 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_009(entries=None):
    """تقرير حتمي 009 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'رسالة'),
        'الملخص 01: ' + format_count(total + 1, 'بطاقة'),
        'الملخص 02: ' + format_count(total + 2, 'ملف'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'دقيقة'),
        'فشل 04: ' + format_count(total + 4, 'دقيقة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_010(entries=None):
    """تقرير حتمي 010 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'ملف'),
        'الحفظ 01: ' + format_count(total + 1, 'ملف'),
        'الإجراء 02: ' + format_count(total + 2, 'رسالة'),
        'البحث 03: ' + format_count(total + 3, 'بطاقة'),
        'التوسيع 04: ' + format_count(total + 4, 'ملف'),
        'المسح 05: ' + format_count(total + 5, 'تنبيه'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_011(entries=None):
    """تقرير حتمي 011 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'رسالة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'بطاقة'),
        'تم 02: ' + format_count(total + 2, 'بطاقة'),
        'تم 03: ' + format_count(total + 3, 'رسالة'),
        'التوسيع 04: ' + format_count(total + 4, 'سطر'),
        'البحث 05: ' + format_count(total + 5, 'أمر'),
        'التحديث 06: ' + format_count(total + 6, 'تنبيه'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'مهمة'),
        'الملخص 08: ' + format_count(total + 8, 'أمر'),
        'جارٍ التنفيذ 09: ' + format_count(total + 9, 'رسالة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_012(entries=None):
    """تقرير حتمي 012 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'تنبيه'),
        'المسح 01: ' + format_count(total + 1, 'مهمة'),
        'التوسيع 02: ' + format_count(total + 2, 'مهمة'),
        'التحديث 03: ' + format_count(total + 3, 'تنبيه'),
        'التراجع 04: ' + format_count(total + 4, 'أمر'),
        'المزيد 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_013(entries=None):
    """تقرير حتمي 013 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'سطر'),
        'الحالة 01: ' + format_count(total + 1, 'تنبيه'),
        'التراجع 02: ' + format_count(total + 2, 'تنبيه'),
        'التوسيع 03: ' + format_count(total + 3, 'دقيقة'),
        'المزيد 04: ' + format_count(total + 4, 'مهمة'),
        'التصفية 05: ' + format_count(total + 5, 'دقيقة'),
        'التأكيد 06: ' + format_count(total + 6, 'مهمة'),
        'التوسيع 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_014(entries=None):
    """تقرير حتمي 014 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'سطر'),
        'الحالة 01: ' + format_count(total + 1, 'تنبيه'),
        'العرض 02: ' + format_count(total + 2, 'أمر'),
        'العرض 03: ' + format_count(total + 3, 'بطاقة'),
        'التحديث 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_015(entries=None):
    """تقرير حتمي 015 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'ملف'),
        'أقل 01: ' + format_count(total + 1, 'بطاقة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'رسالة'),
        'الملخص 03: ' + format_count(total + 3, 'سطر'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_016(entries=None):
    """تقرير حتمي 016 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'مهمة'),
        'العرض 01: ' + format_count(total + 1, 'دقيقة'),
        'تم 02: ' + format_count(total + 2, 'سطر'),
        'التأكيد 03: ' + format_count(total + 3, 'تنبيه'),
        'المسح 04: ' + format_count(total + 4, 'دقيقة'),
        'المزيد 05: ' + format_count(total + 5, 'بطاقة'),
        'التوسيع 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_017(entries=None):
    """تقرير حتمي 017 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'أمر'),
        'الإجراء 01: ' + format_count(total + 1, 'مهمة'),
        'الملخص 02: ' + format_count(total + 2, 'سطر'),
        'الاسترجاع 03: ' + format_count(total + 3, 'أمر'),
        'الطي 04: ' + format_count(total + 4, 'مهمة'),
        'المسح 05: ' + format_count(total + 5, 'أمر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_018(entries=None):
    """تقرير حتمي 018 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'سطر'),
        'التراجع 01: ' + format_count(total + 1, 'ملف'),
        'أقل 02: ' + format_count(total + 2, 'ملف'),
        'المسح 03: ' + format_count(total + 3, 'بطاقة'),
        'التفاصيل 04: ' + format_count(total + 4, 'مهمة'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'تنبيه'),
        'الترتيب 06: ' + format_count(total + 6, 'مهمة'),
        'التوسيع 07: ' + format_count(total + 7, 'بطاقة'),
        'التفاصيل 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_019(entries=None):
    """تقرير حتمي 019 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'دقيقة'),
        'البحث 01: ' + format_count(total + 1, 'أمر'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'مهمة'),
        'التحديث 03: ' + format_count(total + 3, 'ملف'),
        'الإخفاء 04: ' + format_count(total + 4, 'ملف'),
        'الترتيب 05: ' + format_count(total + 5, 'أمر'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_020(entries=None):
    """تقرير حتمي 020 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'رسالة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'بطاقة'),
        'التصفية 02: ' + format_count(total + 2, 'أمر'),
        'الحفظ 03: ' + format_count(total + 3, 'أمر'),
        'الحفظ 04: ' + format_count(total + 4, 'مهمة'),
        'الفرز 05: ' + format_count(total + 5, 'بطاقة'),
        'الحفظ 06: ' + format_count(total + 6, 'سطر'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'تنبيه'),
        'بانتظار المراجعة 08: ' + format_count(total + 8, 'ملف'),
        'التوسيع 09: ' + format_count(total + 9, 'بطاقة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_021(entries=None):
    """تقرير حتمي 021 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'بطاقة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'دقيقة'),
        'التوسيع 02: ' + format_count(total + 2, 'ملف'),
        'المسح 03: ' + format_count(total + 3, 'ملف'),
        'الفرز 04: ' + format_count(total + 4, 'أمر'),
        'التأكيد 05: ' + format_count(total + 5, 'ملف'),
        'فشل 06: ' + format_count(total + 6, 'دقيقة'),
        'التأكيد 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_022(entries=None):
    """تقرير حتمي 022 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'تنبيه'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'رسالة'),
        'تم 02: ' + format_count(total + 2, 'ملف'),
        'الاسترجاع 03: ' + format_count(total + 3, 'دقيقة'),
        'الملخص 04: ' + format_count(total + 4, 'أمر'),
        'الترتيب 05: ' + format_count(total + 5, 'دقيقة'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'بطاقة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_023(entries=None):
    """تقرير حتمي 023 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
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
        'المسح 02: ' + format_count(total + 2, 'مهمة'),
        'البحث 03: ' + format_count(total + 3, 'أمر'),
        'التحديث 04: ' + format_count(total + 4, 'رسالة'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_024(entries=None):
    """تقرير حتمي 024 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'رسالة'),
        'الإخفاء 01: ' + format_count(total + 1, 'ملف'),
        'الملخص 02: ' + format_count(total + 2, 'رسالة'),
        'التحديث 03: ' + format_count(total + 3, 'بطاقة'),
        'التوسيع 04: ' + format_count(total + 4, 'مهمة'),
        'الإخفاء 05: ' + format_count(total + 5, 'سطر'),
        'التحديث 06: ' + format_count(total + 6, 'سطر'),
        'التحديث 07: ' + format_count(total + 7, 'بطاقة'),
        'أقل 08: ' + format_count(total + 8, 'أمر'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_025(entries=None):
    """تقرير حتمي 025 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'دقيقة'),
        'التراجع 01: ' + format_count(total + 1, 'دقيقة'),
        'الحالة 02: ' + format_count(total + 2, 'ملف'),
        'التفاصيل 03: ' + format_count(total + 3, 'أمر'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_026(entries=None):
    """تقرير حتمي 026 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'أمر'),
        'أقل 01: ' + format_count(total + 1, 'ملف'),
        'العرض 02: ' + format_count(total + 2, 'سطر'),
        'التصفية 03: ' + format_count(total + 3, 'دقيقة'),
        'الملخص 04: ' + format_count(total + 4, 'رسالة'),
        'الطي 05: ' + format_count(total + 5, 'مهمة'),
        'الإخفاء 06: ' + format_count(total + 6, 'ملف'),
        'التراجع 07: ' + format_count(total + 7, 'سطر'),
        'الإخفاء 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_qssblocks_027(entries=None):
    """تقرير حتمي 027 لمساحة السمة — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'مهمة'),
        'التأكيد 01: ' + format_count(total + 1, 'ملف'),
        'الإجراء 02: ' + format_count(total + 2, 'بطاقة'),
        'الحفظ 03: ' + format_count(total + 3, 'تنبيه'),
        'الإجراء 04: ' + format_count(total + 4, 'مهمة'),
        'البحث 05: ' + format_count(total + 5, 'سطر'),
        'التصفية 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'ThemeQssblocks00Card', 'ThemeQssblocks01Card', 'ThemeQssblocks02Card', '_report_qssblocks_001', '_report_qssblocks_002', '_report_qssblocks_003', '_report_qssblocks_004', '_report_qssblocks_005', '_report_qssblocks_006', '_report_qssblocks_007', '_report_qssblocks_008', '_report_qssblocks_009', '_report_qssblocks_010', '_report_qssblocks_011', '_report_qssblocks_012', '_report_qssblocks_013', '_report_qssblocks_014', '_report_qssblocks_015', '_report_qssblocks_016', '_report_qssblocks_017', '_report_qssblocks_018', '_report_qssblocks_019', '_report_qssblocks_020', '_report_qssblocks_021', '_report_qssblocks_022', '_report_qssblocks_023', '_report_qssblocks_024', '_report_qssblocks_025', '_report_qssblocks_026', '_report_qssblocks_027']
