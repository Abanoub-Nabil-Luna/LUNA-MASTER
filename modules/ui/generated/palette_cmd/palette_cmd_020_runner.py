# -*- coding: utf-8 -*-
"""مكونات واجهة لوحة الأوامر — حزمة runner رقم 20.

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
DEFAULTS = {'الفرز': 45, 'بانتظار_المراجعة': 53, 'التحديث': 53, 'التصفية': 35}
LABELS = {'action': 'الحفظ', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'تنبيه'}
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


class Palette_cmdRunner00Card(QFrame):
    """بطاقة لوحة الأوامر — runner، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='لوحة الأوامر · runner 20 · التفاصيل'):
        super().__init__(parent)
        self.setObjectName('luna_gen_palette_cmd_runner_20_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'runner'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_palette_cmd_runner_20_00_header')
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


class Palette_cmdRunner01Card(QFrame):
    """بطاقة لوحة الأوامر — runner، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='لوحة الأوامر · runner 20 · المسح'):
        super().__init__(parent)
        self.setObjectName('luna_gen_palette_cmd_runner_20_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'runner'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_palette_cmd_runner_20_01_header')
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


class Palette_cmdRunner02Card(QFrame):
    """بطاقة لوحة الأوامر — runner، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='لوحة الأوامر · runner 20 · التراجع'):
        super().__init__(parent)
        self.setObjectName('luna_gen_palette_cmd_runner_20_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'runner'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_palette_cmd_runner_20_02_header')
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



def _report_runner_001(entries=None):
    """تقرير حتمي 001 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'ملف'),
        'التأكيد 01: ' + format_count(total + 1, 'ملف'),
        'المزيد 02: ' + format_count(total + 2, 'تنبيه'),
        'المسح 03: ' + format_count(total + 3, 'أمر'),
        'التراجع 04: ' + format_count(total + 4, 'بطاقة'),
        'المزيد 05: ' + format_count(total + 5, 'رسالة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_002(entries=None):
    """تقرير حتمي 002 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'أمر'),
        'العرض 01: ' + format_count(total + 1, 'ملف'),
        'الاسترجاع 02: ' + format_count(total + 2, 'دقيقة'),
        'التفاصيل 03: ' + format_count(total + 3, 'سطر'),
        'الترتيب 04: ' + format_count(total + 4, 'أمر'),
        'التفاصيل 05: ' + format_count(total + 5, 'سطر'),
        'المزيد 06: ' + format_count(total + 6, 'دقيقة'),
        'الاسترجاع 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_003(entries=None):
    """تقرير حتمي 003 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'دقيقة'),
        'المسح 01: ' + format_count(total + 1, 'ملف'),
        'التراجع 02: ' + format_count(total + 2, 'ملف'),
        'التأكيد 03: ' + format_count(total + 3, 'بطاقة'),
        'التوسيع 04: ' + format_count(total + 4, 'مهمة'),
        'التوسيع 05: ' + format_count(total + 5, 'مهمة'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_004(entries=None):
    """تقرير حتمي 004 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'أمر'),
        'أقل 01: ' + format_count(total + 1, 'سطر'),
        'التأكيد 02: ' + format_count(total + 2, 'دقيقة'),
        'العرض 03: ' + format_count(total + 3, 'أمر'),
        'المزيد 04: ' + format_count(total + 4, 'مهمة'),
        'الإخفاء 05: ' + format_count(total + 5, 'ملف'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_005(entries=None):
    """تقرير حتمي 005 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'ملف'),
        'التأكيد 01: ' + format_count(total + 1, 'دقيقة'),
        'تم 02: ' + format_count(total + 2, 'دقيقة'),
        'التوسيع 03: ' + format_count(total + 3, 'ملف'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_006(entries=None):
    """تقرير حتمي 006 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'تنبيه'),
        'الطي 01: ' + format_count(total + 1, 'أمر'),
        'الإخفاء 02: ' + format_count(total + 2, 'تنبيه'),
        'الإخفاء 03: ' + format_count(total + 3, 'بطاقة'),
        'تم 04: ' + format_count(total + 4, 'تنبيه'),
        'تم 05: ' + format_count(total + 5, 'ملف'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'رسالة'),
        'الطي 07: ' + format_count(total + 7, 'مهمة'),
        'التصفية 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_007(entries=None):
    """تقرير حتمي 007 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'دقيقة'),
        'الفرز 01: ' + format_count(total + 1, 'بطاقة'),
        'المزيد 02: ' + format_count(total + 2, 'سطر'),
        'تم 03: ' + format_count(total + 3, 'ملف'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_008(entries=None):
    """تقرير حتمي 008 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'ملف'),
        'فشل 01: ' + format_count(total + 1, 'سطر'),
        'الملخص 02: ' + format_count(total + 2, 'مهمة'),
        'المزيد 03: ' + format_count(total + 3, 'سطر'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_009(entries=None):
    """تقرير حتمي 009 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'مهمة'),
        'الإجراء 01: ' + format_count(total + 1, 'بطاقة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'ملف'),
        'المسح 03: ' + format_count(total + 3, 'أمر'),
        'فشل 04: ' + format_count(total + 4, 'تنبيه'),
        'الإجراء 05: ' + format_count(total + 5, 'رسالة'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_010(entries=None):
    """تقرير حتمي 010 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'سطر'),
        'التوسيع 01: ' + format_count(total + 1, 'بطاقة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'أمر'),
        'أقل 03: ' + format_count(total + 3, 'أمر'),
        'فشل 04: ' + format_count(total + 4, 'سطر'),
        'فشل 05: ' + format_count(total + 5, 'بطاقة'),
        'الترتيب 06: ' + format_count(total + 6, 'بطاقة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_011(entries=None):
    """تقرير حتمي 011 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'تنبيه'),
        'الحالة 01: ' + format_count(total + 1, 'تنبيه'),
        'الفرز 02: ' + format_count(total + 2, 'سطر'),
        'المزيد 03: ' + format_count(total + 3, 'دقيقة'),
        'الفرز 04: ' + format_count(total + 4, 'ملف'),
        'فشل 05: ' + format_count(total + 5, 'دقيقة'),
        'الإجراء 06: ' + format_count(total + 6, 'مهمة'),
        'الإخفاء 07: ' + format_count(total + 7, 'بطاقة'),
        'الإخفاء 08: ' + format_count(total + 8, 'دقيقة'),
        'التصفية 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_012(entries=None):
    """تقرير حتمي 012 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'ملف'),
        'المزيد 01: ' + format_count(total + 1, 'أمر'),
        'التصفية 02: ' + format_count(total + 2, 'دقيقة'),
        'العرض 03: ' + format_count(total + 3, 'بطاقة'),
        'الاسترجاع 04: ' + format_count(total + 4, 'ملف'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_013(entries=None):
    """تقرير حتمي 013 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'رسالة'),
        'الإجراء 01: ' + format_count(total + 1, 'دقيقة'),
        'العرض 02: ' + format_count(total + 2, 'تنبيه'),
        'الاسترجاع 03: ' + format_count(total + 3, 'مهمة'),
        'المسح 04: ' + format_count(total + 4, 'دقيقة'),
        'أقل 05: ' + format_count(total + 5, 'أمر'),
        'التفاصيل 06: ' + format_count(total + 6, 'ملف'),
        'البحث 07: ' + format_count(total + 7, 'تنبيه'),
        'الاسترجاع 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_014(entries=None):
    """تقرير حتمي 014 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'رسالة'),
        'البحث 01: ' + format_count(total + 1, 'بطاقة'),
        'أقل 02: ' + format_count(total + 2, 'أمر'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'ملف'),
        'التأكيد 04: ' + format_count(total + 4, 'ملف'),
        'الإجراء 05: ' + format_count(total + 5, 'رسالة'),
        'الفرز 06: ' + format_count(total + 6, 'مهمة'),
        'التحديث 07: ' + format_count(total + 7, 'تنبيه'),
        'التراجع 08: ' + format_count(total + 8, 'رسالة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_015(entries=None):
    """تقرير حتمي 015 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'ملف'),
        'التراجع 01: ' + format_count(total + 1, 'بطاقة'),
        'التصفية 02: ' + format_count(total + 2, 'تنبيه'),
        'الإخفاء 03: ' + format_count(total + 3, 'تنبيه'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_016(entries=None):
    """تقرير حتمي 016 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'رسالة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'مهمة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'ملف'),
        'الاسترجاع 03: ' + format_count(total + 3, 'دقيقة'),
        'التراجع 04: ' + format_count(total + 4, 'بطاقة'),
        'التراجع 05: ' + format_count(total + 5, 'دقيقة'),
        'البحث 06: ' + format_count(total + 6, 'سطر'),
        'التأكيد 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_017(entries=None):
    """تقرير حتمي 017 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'ملف'),
        'المزيد 01: ' + format_count(total + 1, 'مهمة'),
        'المسح 02: ' + format_count(total + 2, 'سطر'),
        'الإجراء 03: ' + format_count(total + 3, 'تنبيه'),
        'الملخص 04: ' + format_count(total + 4, 'ملف'),
        'الترتيب 05: ' + format_count(total + 5, 'رسالة'),
        'التأكيد 06: ' + format_count(total + 6, 'دقيقة'),
        'المزيد 07: ' + format_count(total + 7, 'تنبيه'),
        'التوسيع 08: ' + format_count(total + 8, 'دقيقة'),
        'جارٍ التنفيذ 09: ' + format_count(total + 9, 'دقيقة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_018(entries=None):
    """تقرير حتمي 018 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'مهمة'),
        'الملخص 01: ' + format_count(total + 1, 'رسالة'),
        'الترتيب 02: ' + format_count(total + 2, 'رسالة'),
        'التأكيد 03: ' + format_count(total + 3, 'سطر'),
        'الترتيب 04: ' + format_count(total + 4, 'دقيقة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_019(entries=None):
    """تقرير حتمي 019 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'أمر'),
        'التحديث 01: ' + format_count(total + 1, 'بطاقة'),
        'التفاصيل 02: ' + format_count(total + 2, 'سطر'),
        'الترتيب 03: ' + format_count(total + 3, 'بطاقة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_020(entries=None):
    """تقرير حتمي 020 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'دقيقة'),
        'الترتيب 01: ' + format_count(total + 1, 'أمر'),
        'تم 02: ' + format_count(total + 2, 'دقيقة'),
        'التأكيد 03: ' + format_count(total + 3, 'تنبيه'),
        'الفرز 04: ' + format_count(total + 4, 'أمر'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'رسالة'),
        'البحث 06: ' + format_count(total + 6, 'رسالة'),
        'الاسترجاع 07: ' + format_count(total + 7, 'بطاقة'),
        'التأكيد 08: ' + format_count(total + 8, 'مهمة'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_021(entries=None):
    """تقرير حتمي 021 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'مهمة'),
        'الاسترجاع 01: ' + format_count(total + 1, 'بطاقة'),
        'التأكيد 02: ' + format_count(total + 2, 'تنبيه'),
        'البحث 03: ' + format_count(total + 3, 'رسالة'),
        'التراجع 04: ' + format_count(total + 4, 'مهمة'),
        'الطي 05: ' + format_count(total + 5, 'رسالة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_022(entries=None):
    """تقرير حتمي 022 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'مهمة'),
        'التصفية 01: ' + format_count(total + 1, 'دقيقة'),
        'الإخفاء 02: ' + format_count(total + 2, 'دقيقة'),
        'التوسيع 03: ' + format_count(total + 3, 'ملف'),
        'التوسيع 04: ' + format_count(total + 4, 'ملف'),
        'الترتيب 05: ' + format_count(total + 5, 'ملف'),
        'العرض 06: ' + format_count(total + 6, 'رسالة'),
        'تم 07: ' + format_count(total + 7, 'أمر'),
        'الحفظ 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_023(entries=None):
    """تقرير حتمي 023 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'أمر'),
        'تم 01: ' + format_count(total + 1, 'رسالة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'سطر'),
        'الحالة 03: ' + format_count(total + 3, 'بطاقة'),
        'الإجراء 04: ' + format_count(total + 4, 'سطر'),
        'الإجراء 05: ' + format_count(total + 5, 'ملف'),
        'أقل 06: ' + format_count(total + 6, 'تنبيه'),
        'العرض 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_024(entries=None):
    """تقرير حتمي 024 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'دقيقة'),
        'التأكيد 01: ' + format_count(total + 1, 'مهمة'),
        'الملخص 02: ' + format_count(total + 2, 'تنبيه'),
        'الحفظ 03: ' + format_count(total + 3, 'ملف'),
        'تم 04: ' + format_count(total + 4, 'مهمة'),
        'التحديث 05: ' + format_count(total + 5, 'مهمة'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'تنبيه'),
        'التراجع 07: ' + format_count(total + 7, 'ملف'),
        'أقل 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_025(entries=None):
    """تقرير حتمي 025 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'أمر'),
        'الحالة 01: ' + format_count(total + 1, 'سطر'),
        'الحفظ 02: ' + format_count(total + 2, 'بطاقة'),
        'التوسيع 03: ' + format_count(total + 3, 'أمر'),
        'التراجع 04: ' + format_count(total + 4, 'دقيقة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_026(entries=None):
    """تقرير حتمي 026 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'أمر'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'مهمة'),
        'الحفظ 02: ' + format_count(total + 2, 'سطر'),
        'الملخص 03: ' + format_count(total + 3, 'سطر'),
        'التأكيد 04: ' + format_count(total + 4, 'ملف'),
        'المزيد 05: ' + format_count(total + 5, 'تنبيه'),
        'الإجراء 06: ' + format_count(total + 6, 'تنبيه'),
        'الاسترجاع 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_runner_027(entries=None):
    """تقرير حتمي 027 لمساحة لوحة الأوامر — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'تنبيه'),
        'المزيد 01: ' + format_count(total + 1, 'مهمة'),
        'الفرز 02: ' + format_count(total + 2, 'رسالة'),
        'الطي 03: ' + format_count(total + 3, 'سطر'),
        'الطي 04: ' + format_count(total + 4, 'أمر'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'مهمة'),
        'التصفية 06: ' + format_count(total + 6, 'ملف'),
        'الحفظ 07: ' + format_count(total + 7, 'أمر'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'Palette_cmdRunner00Card', 'Palette_cmdRunner01Card', 'Palette_cmdRunner02Card', '_report_runner_001', '_report_runner_002', '_report_runner_003', '_report_runner_004', '_report_runner_005', '_report_runner_006', '_report_runner_007', '_report_runner_008', '_report_runner_009', '_report_runner_010', '_report_runner_011', '_report_runner_012', '_report_runner_013', '_report_runner_014', '_report_runner_015', '_report_runner_016', '_report_runner_017', '_report_runner_018', '_report_runner_019', '_report_runner_020', '_report_runner_021', '_report_runner_022', '_report_runner_023', '_report_runner_024', '_report_runner_025', '_report_runner_026', '_report_runner_027']
