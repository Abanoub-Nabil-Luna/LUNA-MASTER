# -*- coding: utf-8 -*-
"""مكونات واجهة الإعدادات — حزمة toggles رقم 14.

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
DEFAULTS = {'البحث': 40, 'التوسيع': 36, 'العرض': 4, 'التحديث': 99, 'الإجراء': 2, 'الحالة': 9}
LABELS = {'action': 'الفرز', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'أمر'}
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


class SettingsToggles00Card(QFrame):
    """بطاقة الإعدادات — toggles، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الإعدادات · toggles 14 · بانتظار المراجعة'):
        super().__init__(parent)
        self.setObjectName('luna_gen_settings_toggles_14_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'toggles'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_settings_toggles_14_00_header')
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


class SettingsToggles01Card(QFrame):
    """بطاقة الإعدادات — toggles، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الإعدادات · toggles 14 · الإجراء'):
        super().__init__(parent)
        self.setObjectName('luna_gen_settings_toggles_14_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'toggles'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_settings_toggles_14_01_header')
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


class SettingsToggles02Card(QFrame):
    """بطاقة الإعدادات — toggles، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الإعدادات · toggles 14 · بانتظار المراجعة'):
        super().__init__(parent)
        self.setObjectName('luna_gen_settings_toggles_14_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'toggles'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_settings_toggles_14_02_header')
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



def _report_toggles_001(entries=None):
    """تقرير حتمي 001 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'تنبيه'),
        'أقل 01: ' + format_count(total + 1, 'رسالة'),
        'التراجع 02: ' + format_count(total + 2, 'تنبيه'),
        'الملخص 03: ' + format_count(total + 3, 'بطاقة'),
        'الملخص 04: ' + format_count(total + 4, 'رسالة'),
        'المسح 05: ' + format_count(total + 5, 'ملف'),
        'الاسترجاع 06: ' + format_count(total + 6, 'دقيقة'),
        'التفاصيل 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_002(entries=None):
    """تقرير حتمي 002 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'تنبيه'),
        'الفرز 01: ' + format_count(total + 1, 'أمر'),
        'الإخفاء 02: ' + format_count(total + 2, 'ملف'),
        'التصفية 03: ' + format_count(total + 3, 'سطر'),
        'التصفية 04: ' + format_count(total + 4, 'مهمة'),
        'أقل 05: ' + format_count(total + 5, 'مهمة'),
        'المزيد 06: ' + format_count(total + 6, 'تنبيه'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'تنبيه'),
        'الحالة 08: ' + format_count(total + 8, 'دقيقة'),
        'الفرز 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_003(entries=None):
    """تقرير حتمي 003 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'أمر'),
        'التوسيع 01: ' + format_count(total + 1, 'أمر'),
        'الترتيب 02: ' + format_count(total + 2, 'مهمة'),
        'الإخفاء 03: ' + format_count(total + 3, 'بطاقة'),
        'الطي 04: ' + format_count(total + 4, 'أمر'),
        'التفاصيل 05: ' + format_count(total + 5, 'سطر'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'أمر'),
        'فشل 07: ' + format_count(total + 7, 'رسالة'),
        'جارٍ التنفيذ 08: ' + format_count(total + 8, 'دقيقة'),
        'الإخفاء 09: ' + format_count(total + 9, 'أمر'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_004(entries=None):
    """تقرير حتمي 004 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'ملف'),
        'التفاصيل 01: ' + format_count(total + 1, 'دقيقة'),
        'التصفية 02: ' + format_count(total + 2, 'سطر'),
        'الترتيب 03: ' + format_count(total + 3, 'ملف'),
        'الطي 04: ' + format_count(total + 4, 'ملف'),
        'الملخص 05: ' + format_count(total + 5, 'دقيقة'),
        'أقل 06: ' + format_count(total + 6, 'مهمة'),
        'الترتيب 07: ' + format_count(total + 7, 'أمر'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_005(entries=None):
    """تقرير حتمي 005 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'مهمة'),
        'الحفظ 01: ' + format_count(total + 1, 'دقيقة'),
        'الإجراء 02: ' + format_count(total + 2, 'دقيقة'),
        'الاسترجاع 03: ' + format_count(total + 3, 'دقيقة'),
        'الطي 04: ' + format_count(total + 4, 'رسالة'),
        'التحديث 05: ' + format_count(total + 5, 'مهمة'),
        'التأكيد 06: ' + format_count(total + 6, 'دقيقة'),
        'البحث 07: ' + format_count(total + 7, 'تنبيه'),
        'المزيد 08: ' + format_count(total + 8, 'تنبيه'),
        'الترتيب 09: ' + format_count(total + 9, 'دقيقة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_006(entries=None):
    """تقرير حتمي 006 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'أمر'),
        'التراجع 01: ' + format_count(total + 1, 'رسالة'),
        'المسح 02: ' + format_count(total + 2, 'ملف'),
        'التأكيد 03: ' + format_count(total + 3, 'رسالة'),
        'الإخفاء 04: ' + format_count(total + 4, 'رسالة'),
        'التفاصيل 05: ' + format_count(total + 5, 'رسالة'),
        'الإجراء 06: ' + format_count(total + 6, 'رسالة'),
        'التراجع 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_007(entries=None):
    """تقرير حتمي 007 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'بطاقة'),
        'التحديث 01: ' + format_count(total + 1, 'سطر'),
        'المسح 02: ' + format_count(total + 2, 'مهمة'),
        'التفاصيل 03: ' + format_count(total + 3, 'رسالة'),
        'التحديث 04: ' + format_count(total + 4, 'تنبيه'),
        'الترتيب 05: ' + format_count(total + 5, 'ملف'),
        'الاسترجاع 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_008(entries=None):
    """تقرير حتمي 008 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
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
        'الإخفاء 02: ' + format_count(total + 2, 'رسالة'),
        'التراجع 03: ' + format_count(total + 3, 'تنبيه'),
        'المزيد 04: ' + format_count(total + 4, 'بطاقة'),
        'التأكيد 05: ' + format_count(total + 5, 'سطر'),
        'التحديث 06: ' + format_count(total + 6, 'تنبيه'),
        'أقل 07: ' + format_count(total + 7, 'دقيقة'),
        'التفاصيل 08: ' + format_count(total + 8, 'أمر'),
        'جارٍ التنفيذ 09: ' + format_count(total + 9, 'تنبيه'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_009(entries=None):
    """تقرير حتمي 009 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'أمر'),
        'الفرز 01: ' + format_count(total + 1, 'سطر'),
        'الاسترجاع 02: ' + format_count(total + 2, 'رسالة'),
        'تم 03: ' + format_count(total + 3, 'رسالة'),
        'التراجع 04: ' + format_count(total + 4, 'مهمة'),
        'الترتيب 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_010(entries=None):
    """تقرير حتمي 010 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'سطر'),
        'التوسيع 01: ' + format_count(total + 1, 'مهمة'),
        'الملخص 02: ' + format_count(total + 2, 'أمر'),
        'أقل 03: ' + format_count(total + 3, 'مهمة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_011(entries=None):
    """تقرير حتمي 011 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'دقيقة'),
        'التراجع 01: ' + format_count(total + 1, 'تنبيه'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'أمر'),
        'الإجراء 03: ' + format_count(total + 3, 'ملف'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_012(entries=None):
    """تقرير حتمي 012 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'رسالة'),
        'المزيد 01: ' + format_count(total + 1, 'دقيقة'),
        'الحفظ 02: ' + format_count(total + 2, 'مهمة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'ملف'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_013(entries=None):
    """تقرير حتمي 013 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'ملف'),
        'الطي 01: ' + format_count(total + 1, 'تنبيه'),
        'التصفية 02: ' + format_count(total + 2, 'تنبيه'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'تنبيه'),
        'التأكيد 04: ' + format_count(total + 4, 'تنبيه'),
        'المزيد 05: ' + format_count(total + 5, 'بطاقة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_014(entries=None):
    """تقرير حتمي 014 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'تنبيه'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'رسالة'),
        'الملخص 02: ' + format_count(total + 2, 'سطر'),
        'الملخص 03: ' + format_count(total + 3, 'تنبيه'),
        'فشل 04: ' + format_count(total + 4, 'بطاقة'),
        'تم 05: ' + format_count(total + 5, 'دقيقة'),
        'المزيد 06: ' + format_count(total + 6, 'مهمة'),
        'تم 07: ' + format_count(total + 7, 'ملف'),
        'الحالة 08: ' + format_count(total + 8, 'أمر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_015(entries=None):
    """تقرير حتمي 015 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'رسالة'),
        'التصفية 01: ' + format_count(total + 1, 'أمر'),
        'العرض 02: ' + format_count(total + 2, 'ملف'),
        'أقل 03: ' + format_count(total + 3, 'سطر'),
        'فشل 04: ' + format_count(total + 4, 'دقيقة'),
        'التأكيد 05: ' + format_count(total + 5, 'دقيقة'),
        'فشل 06: ' + format_count(total + 6, 'سطر'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'ملف'),
        'التأكيد 08: ' + format_count(total + 8, 'ملف'),
        'بانتظار المراجعة 09: ' + format_count(total + 9, 'رسالة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_016(entries=None):
    """تقرير حتمي 016 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'سطر'),
        'العرض 01: ' + format_count(total + 1, 'تنبيه'),
        'التأكيد 02: ' + format_count(total + 2, 'تنبيه'),
        'فشل 03: ' + format_count(total + 3, 'ملف'),
        'الملخص 04: ' + format_count(total + 4, 'مهمة'),
        'الاسترجاع 05: ' + format_count(total + 5, 'دقيقة'),
        'الحفظ 06: ' + format_count(total + 6, 'مهمة'),
        'الاسترجاع 07: ' + format_count(total + 7, 'رسالة'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_017(entries=None):
    """تقرير حتمي 017 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'دقيقة'),
        'المسح 01: ' + format_count(total + 1, 'بطاقة'),
        'أقل 02: ' + format_count(total + 2, 'مهمة'),
        'المزيد 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_018(entries=None):
    """تقرير حتمي 018 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'بطاقة'),
        'البحث 01: ' + format_count(total + 1, 'ملف'),
        'العرض 02: ' + format_count(total + 2, 'مهمة'),
        'تم 03: ' + format_count(total + 3, 'مهمة'),
        'تم 04: ' + format_count(total + 4, 'سطر'),
        'التوسيع 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_019(entries=None):
    """تقرير حتمي 019 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'أمر'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'رسالة'),
        'التصفية 02: ' + format_count(total + 2, 'رسالة'),
        'المزيد 03: ' + format_count(total + 3, 'دقيقة'),
        'التوسيع 04: ' + format_count(total + 4, 'مهمة'),
        'الحالة 05: ' + format_count(total + 5, 'رسالة'),
        'أقل 06: ' + format_count(total + 6, 'تنبيه'),
        'الطي 07: ' + format_count(total + 7, 'ملف'),
        'الإجراء 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_020(entries=None):
    """تقرير حتمي 020 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'أمر'),
        'الطي 01: ' + format_count(total + 1, 'رسالة'),
        'تم 02: ' + format_count(total + 2, 'بطاقة'),
        'المسح 03: ' + format_count(total + 3, 'بطاقة'),
        'المزيد 04: ' + format_count(total + 4, 'ملف'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_021(entries=None):
    """تقرير حتمي 021 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'رسالة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'رسالة'),
        'الحفظ 02: ' + format_count(total + 2, 'تنبيه'),
        'الملخص 03: ' + format_count(total + 3, 'بطاقة'),
        'التراجع 04: ' + format_count(total + 4, 'رسالة'),
        'التأكيد 05: ' + format_count(total + 5, 'دقيقة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_022(entries=None):
    """تقرير حتمي 022 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'أمر'),
        'الإجراء 01: ' + format_count(total + 1, 'تنبيه'),
        'التوسيع 02: ' + format_count(total + 2, 'بطاقة'),
        'التحديث 03: ' + format_count(total + 3, 'تنبيه'),
        'التفاصيل 04: ' + format_count(total + 4, 'رسالة'),
        'البحث 05: ' + format_count(total + 5, 'تنبيه'),
        'الترتيب 06: ' + format_count(total + 6, 'دقيقة'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'دقيقة'),
        'العرض 08: ' + format_count(total + 8, 'ملف'),
        'البحث 09: ' + format_count(total + 9, 'مهمة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_023(entries=None):
    """تقرير حتمي 023 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'سطر'),
        'التفاصيل 01: ' + format_count(total + 1, 'تنبيه'),
        'الحالة 02: ' + format_count(total + 2, 'مهمة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'مهمة'),
        'الترتيب 04: ' + format_count(total + 4, 'دقيقة'),
        'الإجراء 05: ' + format_count(total + 5, 'رسالة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_024(entries=None):
    """تقرير حتمي 024 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'سطر'),
        'الحالة 01: ' + format_count(total + 1, 'مهمة'),
        'الملخص 02: ' + format_count(total + 2, 'سطر'),
        'المزيد 03: ' + format_count(total + 3, 'تنبيه'),
        'الإخفاء 04: ' + format_count(total + 4, 'ملف'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_025(entries=None):
    """تقرير حتمي 025 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'ملف'),
        'الفرز 01: ' + format_count(total + 1, 'بطاقة'),
        'الإخفاء 02: ' + format_count(total + 2, 'رسالة'),
        'الطي 03: ' + format_count(total + 3, 'رسالة'),
        'الفرز 04: ' + format_count(total + 4, 'ملف'),
        'الاسترجاع 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_026(entries=None):
    """تقرير حتمي 026 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'أمر'),
        'الترتيب 01: ' + format_count(total + 1, 'رسالة'),
        'التفاصيل 02: ' + format_count(total + 2, 'رسالة'),
        'الملخص 03: ' + format_count(total + 3, 'مهمة'),
        'المزيد 04: ' + format_count(total + 4, 'سطر'),
        'التصفية 05: ' + format_count(total + 5, 'تنبيه'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_toggles_027(entries=None):
    """تقرير حتمي 027 لمساحة الإعدادات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'دقيقة'),
        'تم 01: ' + format_count(total + 1, 'سطر'),
        'البحث 02: ' + format_count(total + 2, 'أمر'),
        'التفاصيل 03: ' + format_count(total + 3, 'مهمة'),
        'التحديث 04: ' + format_count(total + 4, 'رسالة'),
        'البحث 05: ' + format_count(total + 5, 'ملف'),
        'الطي 06: ' + format_count(total + 6, 'بطاقة'),
        'الإخفاء 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'SettingsToggles00Card', 'SettingsToggles01Card', 'SettingsToggles02Card', '_report_toggles_001', '_report_toggles_002', '_report_toggles_003', '_report_toggles_004', '_report_toggles_005', '_report_toggles_006', '_report_toggles_007', '_report_toggles_008', '_report_toggles_009', '_report_toggles_010', '_report_toggles_011', '_report_toggles_012', '_report_toggles_013', '_report_toggles_014', '_report_toggles_015', '_report_toggles_016', '_report_toggles_017', '_report_toggles_018', '_report_toggles_019', '_report_toggles_020', '_report_toggles_021', '_report_toggles_022', '_report_toggles_023', '_report_toggles_024', '_report_toggles_025', '_report_toggles_026', '_report_toggles_027']
