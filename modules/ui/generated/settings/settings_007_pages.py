# -*- coding: utf-8 -*-
"""مكونات واجهة الإعدادات — حزمة pages رقم 07.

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
DEFAULTS = {'المزيد': 4, 'الاسترجاع': 27, 'المسح': 19, 'الحفظ': 35}
LABELS = {'action': 'الحالة', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'مهمة'}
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


class SettingsPages00Card(QFrame):
    """بطاقة الإعدادات — pages، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الإعدادات · pages 07 · الفرز'):
        super().__init__(parent)
        self.setObjectName('luna_gen_settings_pages_07_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'pages'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_settings_pages_07_00_header')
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


class SettingsPages01Card(QFrame):
    """بطاقة الإعدادات — pages، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الإعدادات · pages 07 · أقل'):
        super().__init__(parent)
        self.setObjectName('luna_gen_settings_pages_07_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'pages'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_settings_pages_07_01_header')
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


class SettingsPages02Card(QFrame):
    """بطاقة الإعدادات — pages، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الإعدادات · pages 07 · الترتيب'):
        super().__init__(parent)
        self.setObjectName('luna_gen_settings_pages_07_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'pages'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_settings_pages_07_02_header')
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



def _report_pages_001(entries=None):
    """تقرير حتمي 001 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'أمر'),
        'الترتيب 01: ' + format_count(total + 1, 'مهمة'),
        'الطي 02: ' + format_count(total + 2, 'بطاقة'),
        'الفرز 03: ' + format_count(total + 3, 'سطر'),
        'الفرز 04: ' + format_count(total + 4, 'تنبيه'),
        'الفرز 05: ' + format_count(total + 5, 'مهمة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_002(entries=None):
    """تقرير حتمي 002 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'ملف'),
        'الإخفاء 01: ' + format_count(total + 1, 'رسالة'),
        'الإخفاء 02: ' + format_count(total + 2, 'دقيقة'),
        'التوسيع 03: ' + format_count(total + 3, 'رسالة'),
        'المسح 04: ' + format_count(total + 4, 'ملف'),
        'الملخص 05: ' + format_count(total + 5, 'ملف'),
        'تم 06: ' + format_count(total + 6, 'دقيقة'),
        'الاسترجاع 07: ' + format_count(total + 7, 'ملف'),
        'التوسيع 08: ' + format_count(total + 8, 'رسالة'),
        'الملخص 09: ' + format_count(total + 9, 'أمر'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_003(entries=None):
    """تقرير حتمي 003 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'ملف'),
        'تم 01: ' + format_count(total + 1, 'ملف'),
        'فشل 02: ' + format_count(total + 2, 'سطر'),
        'التصفية 03: ' + format_count(total + 3, 'أمر'),
        'الحفظ 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_004(entries=None):
    """تقرير حتمي 004 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'رسالة'),
        'التوسيع 01: ' + format_count(total + 1, 'رسالة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'تنبيه'),
        'أقل 03: ' + format_count(total + 3, 'تنبيه'),
        'الترتيب 04: ' + format_count(total + 4, 'بطاقة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_005(entries=None):
    """تقرير حتمي 005 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'بطاقة'),
        'الحفظ 01: ' + format_count(total + 1, 'أمر'),
        'أقل 02: ' + format_count(total + 2, 'مهمة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'مهمة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_006(entries=None):
    """تقرير حتمي 006 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'رسالة'),
        'التحديث 01: ' + format_count(total + 1, 'ملف'),
        'التحديث 02: ' + format_count(total + 2, 'دقيقة'),
        'التحديث 03: ' + format_count(total + 3, 'أمر'),
        'التصفية 04: ' + format_count(total + 4, 'ملف'),
        'تم 05: ' + format_count(total + 5, 'رسالة'),
        'الإجراء 06: ' + format_count(total + 6, 'تنبيه'),
        'الفرز 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_007(entries=None):
    """تقرير حتمي 007 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'سطر'),
        'المسح 01: ' + format_count(total + 1, 'أمر'),
        'التأكيد 02: ' + format_count(total + 2, 'تنبيه'),
        'أقل 03: ' + format_count(total + 3, 'رسالة'),
        'الملخص 04: ' + format_count(total + 4, 'بطاقة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_008(entries=None):
    """تقرير حتمي 008 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'مهمة'),
        'فشل 01: ' + format_count(total + 1, 'ملف'),
        'التفاصيل 02: ' + format_count(total + 2, 'أمر'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'مهمة'),
        'التحديث 04: ' + format_count(total + 4, 'دقيقة'),
        'الطي 05: ' + format_count(total + 5, 'ملف'),
        'تم 06: ' + format_count(total + 6, 'مهمة'),
        'التأكيد 07: ' + format_count(total + 7, 'أمر'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_009(entries=None):
    """تقرير حتمي 009 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'سطر'),
        'الإخفاء 01: ' + format_count(total + 1, 'دقيقة'),
        'التراجع 02: ' + format_count(total + 2, 'مهمة'),
        'تم 03: ' + format_count(total + 3, 'دقيقة'),
        'التفاصيل 04: ' + format_count(total + 4, 'ملف'),
        'التوسيع 05: ' + format_count(total + 5, 'مهمة'),
        'الإجراء 06: ' + format_count(total + 6, 'سطر'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'أمر'),
        'الحالة 08: ' + format_count(total + 8, 'سطر'),
        'التوسيع 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_010(entries=None):
    """تقرير حتمي 010 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'مهمة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'أمر'),
        'التصفية 02: ' + format_count(total + 2, 'بطاقة'),
        'الترتيب 03: ' + format_count(total + 3, 'تنبيه'),
        'الحالة 04: ' + format_count(total + 4, 'أمر'),
        'التفاصيل 05: ' + format_count(total + 5, 'أمر'),
        'الإخفاء 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_011(entries=None):
    """تقرير حتمي 011 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'مهمة'),
        'أقل 01: ' + format_count(total + 1, 'دقيقة'),
        'التحديث 02: ' + format_count(total + 2, 'بطاقة'),
        'التأكيد 03: ' + format_count(total + 3, 'تنبيه'),
        'الاسترجاع 04: ' + format_count(total + 4, 'رسالة'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'ملف'),
        'البحث 06: ' + format_count(total + 6, 'بطاقة'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'مهمة'),
        'التحديث 08: ' + format_count(total + 8, 'أمر'),
        'التفاصيل 09: ' + format_count(total + 9, 'أمر'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_012(entries=None):
    """تقرير حتمي 012 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'ملف'),
        'التراجع 01: ' + format_count(total + 1, 'تنبيه'),
        'العرض 02: ' + format_count(total + 2, 'رسالة'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'رسالة'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_013(entries=None):
    """تقرير حتمي 013 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'أمر'),
        'الحالة 01: ' + format_count(total + 1, 'دقيقة'),
        'المزيد 02: ' + format_count(total + 2, 'ملف'),
        'البحث 03: ' + format_count(total + 3, 'سطر'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_014(entries=None):
    """تقرير حتمي 014 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'تنبيه'),
        'الحالة 01: ' + format_count(total + 1, 'تنبيه'),
        'تم 02: ' + format_count(total + 2, 'سطر'),
        'التحديث 03: ' + format_count(total + 3, 'ملف'),
        'المزيد 04: ' + format_count(total + 4, 'أمر'),
        'المسح 05: ' + format_count(total + 5, 'رسالة'),
        'الترتيب 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_015(entries=None):
    """تقرير حتمي 015 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'ملف'),
        'الحالة 01: ' + format_count(total + 1, 'دقيقة'),
        'التحديث 02: ' + format_count(total + 2, 'بطاقة'),
        'التصفية 03: ' + format_count(total + 3, 'رسالة'),
        'التحديث 04: ' + format_count(total + 4, 'رسالة'),
        'الطي 05: ' + format_count(total + 5, 'مهمة'),
        'التراجع 06: ' + format_count(total + 6, 'أمر'),
        'التفاصيل 07: ' + format_count(total + 7, 'دقيقة'),
        'التفاصيل 08: ' + format_count(total + 8, 'تنبيه'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_016(entries=None):
    """تقرير حتمي 016 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'أمر'),
        'الترتيب 01: ' + format_count(total + 1, 'رسالة'),
        'التراجع 02: ' + format_count(total + 2, 'رسالة'),
        'التصفية 03: ' + format_count(total + 3, 'ملف'),
        'التأكيد 04: ' + format_count(total + 4, 'بطاقة'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_017(entries=None):
    """تقرير حتمي 017 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'أمر'),
        'الإجراء 01: ' + format_count(total + 1, 'دقيقة'),
        'العرض 02: ' + format_count(total + 2, 'رسالة'),
        'المسح 03: ' + format_count(total + 3, 'بطاقة'),
        'المزيد 04: ' + format_count(total + 4, 'مهمة'),
        'أقل 05: ' + format_count(total + 5, 'رسالة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_018(entries=None):
    """تقرير حتمي 018 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'أمر'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'ملف'),
        'الحفظ 02: ' + format_count(total + 2, 'دقيقة'),
        'البحث 03: ' + format_count(total + 3, 'دقيقة'),
        'العرض 04: ' + format_count(total + 4, 'ملف'),
        'تم 05: ' + format_count(total + 5, 'ملف'),
        'الملخص 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_019(entries=None):
    """تقرير حتمي 019 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'مهمة'),
        'الإجراء 01: ' + format_count(total + 1, 'سطر'),
        'التأكيد 02: ' + format_count(total + 2, 'دقيقة'),
        'العرض 03: ' + format_count(total + 3, 'مهمة'),
        'أقل 04: ' + format_count(total + 4, 'دقيقة'),
        'الترتيب 05: ' + format_count(total + 5, 'دقيقة'),
        'الطي 06: ' + format_count(total + 6, 'تنبيه'),
        'الإجراء 07: ' + format_count(total + 7, 'تنبيه'),
        'التصفية 08: ' + format_count(total + 8, 'تنبيه'),
        'الإخفاء 09: ' + format_count(total + 9, 'ملف'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_020(entries=None):
    """تقرير حتمي 020 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'مهمة'),
        'التراجع 01: ' + format_count(total + 1, 'دقيقة'),
        'تم 02: ' + format_count(total + 2, 'دقيقة'),
        'تم 03: ' + format_count(total + 3, 'بطاقة'),
        'الحالة 04: ' + format_count(total + 4, 'بطاقة'),
        'الإجراء 05: ' + format_count(total + 5, 'بطاقة'),
        'فشل 06: ' + format_count(total + 6, 'بطاقة'),
        'الترتيب 07: ' + format_count(total + 7, 'تنبيه'),
        'التوسيع 08: ' + format_count(total + 8, 'مهمة'),
        'الحالة 09: ' + format_count(total + 9, 'أمر'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_021(entries=None):
    """تقرير حتمي 021 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'رسالة'),
        'التوسيع 01: ' + format_count(total + 1, 'دقيقة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'رسالة'),
        'التراجع 03: ' + format_count(total + 3, 'ملف'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_022(entries=None):
    """تقرير حتمي 022 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'ملف'),
        'الإخفاء 01: ' + format_count(total + 1, 'تنبيه'),
        'الحفظ 02: ' + format_count(total + 2, 'ملف'),
        'الإخفاء 03: ' + format_count(total + 3, 'تنبيه'),
        'الحفظ 04: ' + format_count(total + 4, 'سطر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_023(entries=None):
    """تقرير حتمي 023 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'سطر'),
        'التحديث 01: ' + format_count(total + 1, 'مهمة'),
        'تم 02: ' + format_count(total + 2, 'ملف'),
        'التأكيد 03: ' + format_count(total + 3, 'مهمة'),
        'المزيد 04: ' + format_count(total + 4, 'ملف'),
        'التحديث 05: ' + format_count(total + 5, 'تنبيه'),
        'فشل 06: ' + format_count(total + 6, 'أمر'),
        'الملخص 07: ' + format_count(total + 7, 'مهمة'),
        'العرض 08: ' + format_count(total + 8, 'مهمة'),
        'الحالة 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_024(entries=None):
    """تقرير حتمي 024 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'ملف'),
        'التوسيع 01: ' + format_count(total + 1, 'تنبيه'),
        'الملخص 02: ' + format_count(total + 2, 'مهمة'),
        'الإخفاء 03: ' + format_count(total + 3, 'مهمة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_025(entries=None):
    """تقرير حتمي 025 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'رسالة'),
        'التوسيع 01: ' + format_count(total + 1, 'بطاقة'),
        'الطي 02: ' + format_count(total + 2, 'ملف'),
        'الطي 03: ' + format_count(total + 3, 'سطر'),
        'الحفظ 04: ' + format_count(total + 4, 'تنبيه'),
        'التحديث 05: ' + format_count(total + 5, 'ملف'),
        'التوسيع 06: ' + format_count(total + 6, 'مهمة'),
        'الحفظ 07: ' + format_count(total + 7, 'دقيقة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_026(entries=None):
    """تقرير حتمي 026 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'رسالة'),
        'التحديث 01: ' + format_count(total + 1, 'سطر'),
        'الطي 02: ' + format_count(total + 2, 'دقيقة'),
        'العرض 03: ' + format_count(total + 3, 'مهمة'),
        'الطي 04: ' + format_count(total + 4, 'ملف'),
        'الإخفاء 05: ' + format_count(total + 5, 'مهمة'),
        'المزيد 06: ' + format_count(total + 6, 'أمر'),
        'الإجراء 07: ' + format_count(total + 7, 'دقيقة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_027(entries=None):
    """تقرير حتمي 027 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'رسالة'),
        'التوسيع 01: ' + format_count(total + 1, 'سطر'),
        'فشل 02: ' + format_count(total + 2, 'دقيقة'),
        'التراجع 03: ' + format_count(total + 3, 'رسالة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_pages_028(entries=None):
    """تقرير حتمي 028 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'رسالة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'مهمة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'ملف'),
        'الحفظ 03: ' + format_count(total + 3, 'دقيقة'),
        'الحفظ 04: ' + format_count(total + 4, 'سطر'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'بطاقة'),
        'أقل 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'SettingsPages00Card', 'SettingsPages01Card', 'SettingsPages02Card', '_report_pages_001', '_report_pages_002', '_report_pages_003', '_report_pages_004', '_report_pages_005', '_report_pages_006', '_report_pages_007', '_report_pages_008', '_report_pages_009', '_report_pages_010', '_report_pages_011', '_report_pages_012', '_report_pages_013', '_report_pages_014', '_report_pages_015', '_report_pages_016', '_report_pages_017', '_report_pages_018', '_report_pages_019', '_report_pages_020', '_report_pages_021', '_report_pages_022', '_report_pages_023', '_report_pages_024', '_report_pages_025', '_report_pages_026', '_report_pages_027', '_report_pages_028']
