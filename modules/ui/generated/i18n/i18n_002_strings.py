# -*- coding: utf-8 -*-
"""مكونات واجهة التعريب — حزمة strings رقم 02.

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
DEFAULTS = {'التصفية': 79, 'البحث': 72, 'التفاصيل': 76, 'الحالة': 32, 'الترتيب': 98}
LABELS = {'action': 'الحفظ', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'دقيقة'}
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


class I18nStrings00Card(QFrame):
    """بطاقة التعريب — strings، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التعريب · strings 02 · الطي'):
        super().__init__(parent)
        self.setObjectName('luna_gen_i18n_strings_02_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'strings'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_i18n_strings_02_00_header')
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


class I18nStrings01Card(QFrame):
    """بطاقة التعريب — strings، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التعريب · strings 02 · التراجع'):
        super().__init__(parent)
        self.setObjectName('luna_gen_i18n_strings_02_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'strings'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_i18n_strings_02_01_header')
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


class I18nStrings02Card(QFrame):
    """بطاقة التعريب — strings، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التعريب · strings 02 · التفاصيل'):
        super().__init__(parent)
        self.setObjectName('luna_gen_i18n_strings_02_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'strings'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_i18n_strings_02_02_header')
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



def _report_strings_001(entries=None):
    """تقرير حتمي 001 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'تنبيه'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'ملف'),
        'الملخص 02: ' + format_count(total + 2, 'دقيقة'),
        'المزيد 03: ' + format_count(total + 3, 'دقيقة'),
        'التوسيع 04: ' + format_count(total + 4, 'بطاقة'),
        'الفرز 05: ' + format_count(total + 5, 'مهمة'),
        'الحالة 06: ' + format_count(total + 6, 'سطر'),
        'العرض 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_002(entries=None):
    """تقرير حتمي 002 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'ملف'),
        'الملخص 01: ' + format_count(total + 1, 'أمر'),
        'الترتيب 02: ' + format_count(total + 2, 'مهمة'),
        'التصفية 03: ' + format_count(total + 3, 'أمر'),
        'الفرز 04: ' + format_count(total + 4, 'تنبيه'),
        'المزيد 05: ' + format_count(total + 5, 'سطر'),
        'الطي 06: ' + format_count(total + 6, 'رسالة'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'أمر'),
        'الاسترجاع 08: ' + format_count(total + 8, 'أمر'),
        'التصفية 09: ' + format_count(total + 9, 'مهمة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_003(entries=None):
    """تقرير حتمي 003 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'ملف'),
        'العرض 01: ' + format_count(total + 1, 'رسالة'),
        'المسح 02: ' + format_count(total + 2, 'تنبيه'),
        'التفاصيل 03: ' + format_count(total + 3, 'أمر'),
        'التفاصيل 04: ' + format_count(total + 4, 'بطاقة'),
        'الإخفاء 05: ' + format_count(total + 5, 'بطاقة'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_004(entries=None):
    """تقرير حتمي 004 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'بطاقة'),
        'المسح 01: ' + format_count(total + 1, 'ملف'),
        'تم 02: ' + format_count(total + 2, 'أمر'),
        'الملخص 03: ' + format_count(total + 3, 'رسالة'),
        'التوسيع 04: ' + format_count(total + 4, 'مهمة'),
        'الفرز 05: ' + format_count(total + 5, 'أمر'),
        'التأكيد 06: ' + format_count(total + 6, 'رسالة'),
        'التحديث 07: ' + format_count(total + 7, 'بطاقة'),
        'بانتظار المراجعة 08: ' + format_count(total + 8, 'رسالة'),
        'تم 09: ' + format_count(total + 9, 'دقيقة'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_005(entries=None):
    """تقرير حتمي 005 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'رسالة'),
        'تم 01: ' + format_count(total + 1, 'تنبيه'),
        'التأكيد 02: ' + format_count(total + 2, 'تنبيه'),
        'التوسيع 03: ' + format_count(total + 3, 'ملف'),
        'التأكيد 04: ' + format_count(total + 4, 'سطر'),
        'فشل 05: ' + format_count(total + 5, 'دقيقة'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_006(entries=None):
    """تقرير حتمي 006 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'بطاقة'),
        'الطي 01: ' + format_count(total + 1, 'رسالة'),
        'التوسيع 02: ' + format_count(total + 2, 'سطر'),
        'فشل 03: ' + format_count(total + 3, 'تنبيه'),
        'الحالة 04: ' + format_count(total + 4, 'دقيقة'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'رسالة'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'دقيقة'),
        'الترتيب 07: ' + format_count(total + 7, 'مهمة'),
        'التوسيع 08: ' + format_count(total + 8, 'رسالة'),
        'الإخفاء 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_007(entries=None):
    """تقرير حتمي 007 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'مهمة'),
        'التحديث 01: ' + format_count(total + 1, 'تنبيه'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'سطر'),
        'المسح 03: ' + format_count(total + 3, 'أمر'),
        'الملخص 04: ' + format_count(total + 4, 'ملف'),
        'تم 05: ' + format_count(total + 5, 'تنبيه'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_008(entries=None):
    """تقرير حتمي 008 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'رسالة'),
        'التصفية 01: ' + format_count(total + 1, 'دقيقة'),
        'تم 02: ' + format_count(total + 2, 'رسالة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'سطر'),
        'أقل 04: ' + format_count(total + 4, 'ملف'),
        'المزيد 05: ' + format_count(total + 5, 'رسالة'),
        'الفرز 06: ' + format_count(total + 6, 'سطر'),
        'التحديث 07: ' + format_count(total + 7, 'سطر'),
        'العرض 08: ' + format_count(total + 8, 'سطر'),
        'الإخفاء 09: ' + format_count(total + 9, 'دقيقة'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_009(entries=None):
    """تقرير حتمي 009 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'ملف'),
        'التصفية 01: ' + format_count(total + 1, 'تنبيه'),
        'المسح 02: ' + format_count(total + 2, 'أمر'),
        'الفرز 03: ' + format_count(total + 3, 'سطر'),
        'الفرز 04: ' + format_count(total + 4, 'تنبيه'),
        'الفرز 05: ' + format_count(total + 5, 'سطر'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_010(entries=None):
    """تقرير حتمي 010 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'أمر'),
        'البحث 01: ' + format_count(total + 1, 'تنبيه'),
        'أقل 02: ' + format_count(total + 2, 'مهمة'),
        'التحديث 03: ' + format_count(total + 3, 'رسالة'),
        'الإخفاء 04: ' + format_count(total + 4, 'رسالة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_011(entries=None):
    """تقرير حتمي 011 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'سطر'),
        'الترتيب 01: ' + format_count(total + 1, 'رسالة'),
        'التحديث 02: ' + format_count(total + 2, 'بطاقة'),
        'التحديث 03: ' + format_count(total + 3, 'أمر'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_012(entries=None):
    """تقرير حتمي 012 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'تنبيه'),
        'الاسترجاع 01: ' + format_count(total + 1, 'مهمة'),
        'التصفية 02: ' + format_count(total + 2, 'مهمة'),
        'التصفية 03: ' + format_count(total + 3, 'بطاقة'),
        'الإخفاء 04: ' + format_count(total + 4, 'بطاقة'),
        'الطي 05: ' + format_count(total + 5, 'ملف'),
        'الطي 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_013(entries=None):
    """تقرير حتمي 013 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'سطر'),
        'التوسيع 01: ' + format_count(total + 1, 'تنبيه'),
        'الطي 02: ' + format_count(total + 2, 'رسالة'),
        'الحفظ 03: ' + format_count(total + 3, 'دقيقة'),
        'المزيد 04: ' + format_count(total + 4, 'ملف'),
        'الطي 05: ' + format_count(total + 5, 'تنبيه'),
        'التصفية 06: ' + format_count(total + 6, 'بطاقة'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_014(entries=None):
    """تقرير حتمي 014 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'سطر'),
        'التصفية 01: ' + format_count(total + 1, 'بطاقة'),
        'التصفية 02: ' + format_count(total + 2, 'بطاقة'),
        'الفرز 03: ' + format_count(total + 3, 'سطر'),
        'الإخفاء 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_015(entries=None):
    """تقرير حتمي 015 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'أمر'),
        'فشل 01: ' + format_count(total + 1, 'مهمة'),
        'المسح 02: ' + format_count(total + 2, 'تنبيه'),
        'الترتيب 03: ' + format_count(total + 3, 'رسالة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_016(entries=None):
    """تقرير حتمي 016 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'رسالة'),
        'المسح 01: ' + format_count(total + 1, 'أمر'),
        'الإجراء 02: ' + format_count(total + 2, 'أمر'),
        'البحث 03: ' + format_count(total + 3, 'رسالة'),
        'التوسيع 04: ' + format_count(total + 4, 'أمر'),
        'الملخص 05: ' + format_count(total + 5, 'دقيقة'),
        'التأكيد 06: ' + format_count(total + 6, 'رسالة'),
        'المسح 07: ' + format_count(total + 7, 'بطاقة'),
        'الحالة 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_017(entries=None):
    """تقرير حتمي 017 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'دقيقة'),
        'المسح 01: ' + format_count(total + 1, 'أمر'),
        'التصفية 02: ' + format_count(total + 2, 'بطاقة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'أمر'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'تنبيه'),
        'فشل 05: ' + format_count(total + 5, 'ملف'),
        'التأكيد 06: ' + format_count(total + 6, 'ملف'),
        'التراجع 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_018(entries=None):
    """تقرير حتمي 018 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'رسالة'),
        'التوسيع 01: ' + format_count(total + 1, 'دقيقة'),
        'أقل 02: ' + format_count(total + 2, 'مهمة'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'دقيقة'),
        'البحث 04: ' + format_count(total + 4, 'ملف'),
        'الإجراء 05: ' + format_count(total + 5, 'رسالة'),
        'الفرز 06: ' + format_count(total + 6, 'تنبيه'),
        'الفرز 07: ' + format_count(total + 7, 'دقيقة'),
        'التراجع 08: ' + format_count(total + 8, 'رسالة'),
        'التراجع 09: ' + format_count(total + 9, 'ملف'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_019(entries=None):
    """تقرير حتمي 019 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'بطاقة'),
        'التوسيع 01: ' + format_count(total + 1, 'سطر'),
        'الطي 02: ' + format_count(total + 2, 'بطاقة'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'سطر'),
        'التراجع 04: ' + format_count(total + 4, 'ملف'),
        'الفرز 05: ' + format_count(total + 5, 'سطر'),
        'التوسيع 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_020(entries=None):
    """تقرير حتمي 020 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'بطاقة'),
        'الاسترجاع 01: ' + format_count(total + 1, 'أمر'),
        'التأكيد 02: ' + format_count(total + 2, 'مهمة'),
        'الإخفاء 03: ' + format_count(total + 3, 'سطر'),
        'البحث 04: ' + format_count(total + 4, 'ملف'),
        'التوسيع 05: ' + format_count(total + 5, 'رسالة'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_021(entries=None):
    """تقرير حتمي 021 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'دقيقة'),
        'التوسيع 01: ' + format_count(total + 1, 'أمر'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'رسالة'),
        'الملخص 03: ' + format_count(total + 3, 'مهمة'),
        'التوسيع 04: ' + format_count(total + 4, 'سطر'),
        'الإجراء 05: ' + format_count(total + 5, 'ملف'),
        'التفاصيل 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_022(entries=None):
    """تقرير حتمي 022 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'مهمة'),
        'الترتيب 01: ' + format_count(total + 1, 'سطر'),
        'الطي 02: ' + format_count(total + 2, 'دقيقة'),
        'الإجراء 03: ' + format_count(total + 3, 'دقيقة'),
        'الطي 04: ' + format_count(total + 4, 'سطر'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_023(entries=None):
    """تقرير حتمي 023 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'تنبيه'),
        'أقل 01: ' + format_count(total + 1, 'بطاقة'),
        'الإخفاء 02: ' + format_count(total + 2, 'دقيقة'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'تنبيه'),
        'الترتيب 04: ' + format_count(total + 4, 'ملف'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_024(entries=None):
    """تقرير حتمي 024 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'بطاقة'),
        'تم 01: ' + format_count(total + 1, 'مهمة'),
        'التوسيع 02: ' + format_count(total + 2, 'دقيقة'),
        'المزيد 03: ' + format_count(total + 3, 'دقيقة'),
        'الإخفاء 04: ' + format_count(total + 4, 'ملف'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_025(entries=None):
    """تقرير حتمي 025 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'بطاقة'),
        'المسح 01: ' + format_count(total + 1, 'دقيقة'),
        'الملخص 02: ' + format_count(total + 2, 'أمر'),
        'التوسيع 03: ' + format_count(total + 3, 'مهمة'),
        'أقل 04: ' + format_count(total + 4, 'دقيقة'),
        'الحفظ 05: ' + format_count(total + 5, 'سطر'),
        'البحث 06: ' + format_count(total + 6, 'تنبيه'),
        'المسح 07: ' + format_count(total + 7, 'بطاقة'),
        'التصفية 08: ' + format_count(total + 8, 'دقيقة'),
        'جارٍ التنفيذ 09: ' + format_count(total + 9, 'دقيقة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_026(entries=None):
    """تقرير حتمي 026 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'ملف'),
        'أقل 01: ' + format_count(total + 1, 'سطر'),
        'البحث 02: ' + format_count(total + 2, 'رسالة'),
        'الاسترجاع 03: ' + format_count(total + 3, 'رسالة'),
        'المسح 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_strings_027(entries=None):
    """تقرير حتمي 027 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'أمر'),
        'الاسترجاع 01: ' + format_count(total + 1, 'مهمة'),
        'الفرز 02: ' + format_count(total + 2, 'سطر'),
        'التوسيع 03: ' + format_count(total + 3, 'أمر'),
        'الترتيب 04: ' + format_count(total + 4, 'تنبيه'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'I18nStrings00Card', 'I18nStrings01Card', 'I18nStrings02Card', '_report_strings_001', '_report_strings_002', '_report_strings_003', '_report_strings_004', '_report_strings_005', '_report_strings_006', '_report_strings_007', '_report_strings_008', '_report_strings_009', '_report_strings_010', '_report_strings_011', '_report_strings_012', '_report_strings_013', '_report_strings_014', '_report_strings_015', '_report_strings_016', '_report_strings_017', '_report_strings_018', '_report_strings_019', '_report_strings_020', '_report_strings_021', '_report_strings_022', '_report_strings_023', '_report_strings_024', '_report_strings_025', '_report_strings_026', '_report_strings_027']
