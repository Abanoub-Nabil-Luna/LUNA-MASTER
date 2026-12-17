# -*- coding: utf-8 -*-
"""مكونات واجهة لوحة الأوامر — حزمة runner رقم 08.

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
DEFAULTS = {'البحث': 56, 'الإخفاء': 23, 'التراجع': 16, 'التفاصيل': 74}
LABELS = {'action': 'الملخص', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'مهمة'}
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

    def __init__(self, parent=None, title='لوحة الأوامر · runner 08 · فشل'):
        super().__init__(parent)
        self.setObjectName('luna_gen_palette_cmd_runner_08_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'runner'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_palette_cmd_runner_08_00_header')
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

    def __init__(self, parent=None, title='لوحة الأوامر · runner 08 · المسح'):
        super().__init__(parent)
        self.setObjectName('luna_gen_palette_cmd_runner_08_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'runner'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_palette_cmd_runner_08_01_header')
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

    def __init__(self, parent=None, title='لوحة الأوامر · runner 08 · الطي'):
        super().__init__(parent)
        self.setObjectName('luna_gen_palette_cmd_runner_08_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'runner'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_palette_cmd_runner_08_02_header')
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
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'بطاقة'),
        'الفرز 01: ' + format_count(total + 1, 'دقيقة'),
        'التوسيع 02: ' + format_count(total + 2, 'بطاقة'),
        'فشل 03: ' + format_count(total + 3, 'أمر'),
        'التفاصيل 04: ' + format_count(total + 4, 'سطر'),
        'التحديث 05: ' + format_count(total + 5, 'رسالة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'الإجراء 00: ' + format_count(total + 0, 'رسالة'),
        'الإجراء 01: ' + format_count(total + 1, 'سطر'),
        'التصفية 02: ' + format_count(total + 2, 'مهمة'),
        'فشل 03: ' + format_count(total + 3, 'تنبيه'),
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
        'المزيد 00: ' + format_count(total + 0, 'ملف'),
        'البحث 01: ' + format_count(total + 1, 'بطاقة'),
        'التأكيد 02: ' + format_count(total + 2, 'بطاقة'),
        'الحفظ 03: ' + format_count(total + 3, 'بطاقة'),
        'الترتيب 04: ' + format_count(total + 4, 'أمر'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'ملف'),
        'المسح 06: ' + format_count(total + 6, 'ملف'),
        'الحالة 07: ' + format_count(total + 7, 'أمر'),
        'المسح 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'الملخص 00: ' + format_count(total + 0, 'أمر'),
        'التفاصيل 01: ' + format_count(total + 1, 'تنبيه'),
        'التراجع 02: ' + format_count(total + 2, 'تنبيه'),
        'الترتيب 03: ' + format_count(total + 3, 'تنبيه'),
        'الإجراء 04: ' + format_count(total + 4, 'بطاقة'),
        'الإجراء 05: ' + format_count(total + 5, 'رسالة'),
        'المسح 06: ' + format_count(total + 6, 'أمر'),
        'التحديث 07: ' + format_count(total + 7, 'سطر'),
        'التراجع 08: ' + format_count(total + 8, 'تنبيه'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'المزيد 00: ' + format_count(total + 0, 'رسالة'),
        'التراجع 01: ' + format_count(total + 1, 'دقيقة'),
        'تم 02: ' + format_count(total + 2, 'رسالة'),
        'الترتيب 03: ' + format_count(total + 3, 'سطر'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'مهمة'),
        'التحديث 05: ' + format_count(total + 5, 'تنبيه'),
        'التصفية 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'الإخفاء 00: ' + format_count(total + 0, 'ملف'),
        'المسح 01: ' + format_count(total + 1, 'ملف'),
        'المزيد 02: ' + format_count(total + 2, 'تنبيه'),
        'المزيد 03: ' + format_count(total + 3, 'تنبيه'),
        'الإخفاء 04: ' + format_count(total + 4, 'ملف'),
        'الحالة 05: ' + format_count(total + 5, 'سطر'),
        'الاسترجاع 06: ' + format_count(total + 6, 'رسالة'),
        'التفاصيل 07: ' + format_count(total + 7, 'ملف'),
        'بانتظار المراجعة 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'التصفية 00: ' + format_count(total + 0, 'دقيقة'),
        'فشل 01: ' + format_count(total + 1, 'سطر'),
        'الفرز 02: ' + format_count(total + 2, 'بطاقة'),
        'الإجراء 03: ' + format_count(total + 3, 'دقيقة'),
        'الترتيب 04: ' + format_count(total + 4, 'مهمة'),
        'التصفية 05: ' + format_count(total + 5, 'مهمة'),
        'الإجراء 06: ' + format_count(total + 6, 'ملف'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'المزيد 00: ' + format_count(total + 0, 'بطاقة'),
        'الملخص 01: ' + format_count(total + 1, 'تنبيه'),
        'التوسيع 02: ' + format_count(total + 2, 'دقيقة'),
        'الملخص 03: ' + format_count(total + 3, 'بطاقة'),
        'تم 04: ' + format_count(total + 4, 'دقيقة'),
        'المزيد 05: ' + format_count(total + 5, 'سطر'),
        'تم 06: ' + format_count(total + 6, 'أمر'),
        'المزيد 07: ' + format_count(total + 7, 'سطر'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'الإخفاء 00: ' + format_count(total + 0, 'تنبيه'),
        'الإخفاء 01: ' + format_count(total + 1, 'أمر'),
        'العرض 02: ' + format_count(total + 2, 'تنبيه'),
        'الترتيب 03: ' + format_count(total + 3, 'مهمة'),
        'الحفظ 04: ' + format_count(total + 4, 'تنبيه'),
        'تم 05: ' + format_count(total + 5, 'رسالة'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'رسالة'),
        'الإخفاء 07: ' + format_count(total + 7, 'رسالة'),
        'أقل 08: ' + format_count(total + 8, 'دقيقة'),
        'المزيد 09: ' + format_count(total + 9, 'رسالة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'التوسيع 00: ' + format_count(total + 0, 'ملف'),
        'التأكيد 01: ' + format_count(total + 1, 'تنبيه'),
        'الملخص 02: ' + format_count(total + 2, 'ملف'),
        'التراجع 03: ' + format_count(total + 3, 'ملف'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'دقيقة'),
        'التصفية 05: ' + format_count(total + 5, 'رسالة'),
        'التأكيد 06: ' + format_count(total + 6, 'تنبيه'),
        'فشل 07: ' + format_count(total + 7, 'تنبيه'),
        'الإخفاء 08: ' + format_count(total + 8, 'رسالة'),
        'أقل 09: ' + format_count(total + 9, 'أمر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'المسح 00: ' + format_count(total + 0, 'ملف'),
        'المسح 01: ' + format_count(total + 1, 'مهمة'),
        'فشل 02: ' + format_count(total + 2, 'ملف'),
        'المسح 03: ' + format_count(total + 3, 'سطر'),
        'الحالة 04: ' + format_count(total + 4, 'أمر'),
        'الإجراء 05: ' + format_count(total + 5, 'بطاقة'),
        'المزيد 06: ' + format_count(total + 6, 'ملف'),
        'أقل 07: ' + format_count(total + 7, 'رسالة'),
        'العرض 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'البحث 00: ' + format_count(total + 0, 'مهمة'),
        'التصفية 01: ' + format_count(total + 1, 'رسالة'),
        'التصفية 02: ' + format_count(total + 2, 'دقيقة'),
        'الطي 03: ' + format_count(total + 3, 'بطاقة'),
        'التوسيع 04: ' + format_count(total + 4, 'دقيقة'),
        'المسح 05: ' + format_count(total + 5, 'رسالة'),
        'التوسيع 06: ' + format_count(total + 6, 'أمر'),
        'الطي 07: ' + format_count(total + 7, 'مهمة'),
        'المسح 08: ' + format_count(total + 8, 'ملف'),
        'الحفظ 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'الحالة 00: ' + format_count(total + 0, 'أمر'),
        'فشل 01: ' + format_count(total + 1, 'بطاقة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'دقيقة'),
        'التفاصيل 03: ' + format_count(total + 3, 'ملف'),
        'التحديث 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'التوسيع 00: ' + format_count(total + 0, 'سطر'),
        'البحث 01: ' + format_count(total + 1, 'ملف'),
        'البحث 02: ' + format_count(total + 2, 'مهمة'),
        'أقل 03: ' + format_count(total + 3, 'أمر'),
        'الطي 04: ' + format_count(total + 4, 'مهمة'),
        'العرض 05: ' + format_count(total + 5, 'أمر'),
        'الإجراء 06: ' + format_count(total + 6, 'دقيقة'),
        'الطي 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'المزيد 00: ' + format_count(total + 0, 'بطاقة'),
        'المزيد 01: ' + format_count(total + 1, 'دقيقة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'دقيقة'),
        'المسح 03: ' + format_count(total + 3, 'ملف'),
        'التراجع 04: ' + format_count(total + 4, 'ملف'),
        'الملخص 05: ' + format_count(total + 5, 'تنبيه'),
        'الترتيب 06: ' + format_count(total + 6, 'ملف'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'فشل 00: ' + format_count(total + 0, 'أمر'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'دقيقة'),
        'الحفظ 02: ' + format_count(total + 2, 'ملف'),
        'الإخفاء 03: ' + format_count(total + 3, 'رسالة'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'البحث 00: ' + format_count(total + 0, 'دقيقة'),
        'الإجراء 01: ' + format_count(total + 1, 'دقيقة'),
        'الفرز 02: ' + format_count(total + 2, 'أمر'),
        'التفاصيل 03: ' + format_count(total + 3, 'ملف'),
        'الحفظ 04: ' + format_count(total + 4, 'سطر'),
        'المسح 05: ' + format_count(total + 5, 'رسالة'),
        'الحالة 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'المزيد 00: ' + format_count(total + 0, 'مهمة'),
        'الطي 01: ' + format_count(total + 1, 'سطر'),
        'الحفظ 02: ' + format_count(total + 2, 'أمر'),
        'المزيد 03: ' + format_count(total + 3, 'أمر'),
        'الإجراء 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'بطاقة'),
        'التحديث 01: ' + format_count(total + 1, 'سطر'),
        'التراجع 02: ' + format_count(total + 2, 'دقيقة'),
        'المسح 03: ' + format_count(total + 3, 'مهمة'),
        'الاسترجاع 04: ' + format_count(total + 4, 'سطر'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'فشل 00: ' + format_count(total + 0, 'رسالة'),
        'الفرز 01: ' + format_count(total + 1, 'سطر'),
        'التوسيع 02: ' + format_count(total + 2, 'رسالة'),
        'التأكيد 03: ' + format_count(total + 3, 'أمر'),
        'التراجع 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'تم 00: ' + format_count(total + 0, 'أمر'),
        'المسح 01: ' + format_count(total + 1, 'دقيقة'),
        'التفاصيل 02: ' + format_count(total + 2, 'مهمة'),
        'العرض 03: ' + format_count(total + 3, 'ملف'),
        'التفاصيل 04: ' + format_count(total + 4, 'بطاقة'),
        'فشل 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'التأكيد 00: ' + format_count(total + 0, 'ملف'),
        'المزيد 01: ' + format_count(total + 1, 'دقيقة'),
        'الفرز 02: ' + format_count(total + 2, 'بطاقة'),
        'الترتيب 03: ' + format_count(total + 3, 'بطاقة'),
        'فشل 04: ' + format_count(total + 4, 'سطر'),
        'التوسيع 05: ' + format_count(total + 5, 'بطاقة'),
        'المزيد 06: ' + format_count(total + 6, 'أمر'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'سطر'),
        'بانتظار المراجعة 08: ' + format_count(total + 8, 'سطر'),
        'أقل 09: ' + format_count(total + 9, 'أمر'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'الإجراء 00: ' + format_count(total + 0, 'تنبيه'),
        'الفرز 01: ' + format_count(total + 1, 'دقيقة'),
        'التوسيع 02: ' + format_count(total + 2, 'سطر'),
        'التأكيد 03: ' + format_count(total + 3, 'تنبيه'),
        'تم 04: ' + format_count(total + 4, 'بطاقة'),
        'المسح 05: ' + format_count(total + 5, 'تنبيه'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'أمر'),
        'الملخص 07: ' + format_count(total + 7, 'أمر'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'الطي 00: ' + format_count(total + 0, 'تنبيه'),
        'الاسترجاع 01: ' + format_count(total + 1, 'تنبيه'),
        'العرض 02: ' + format_count(total + 2, 'مهمة'),
        'البحث 03: ' + format_count(total + 3, 'سطر'),
        'التأكيد 04: ' + format_count(total + 4, 'دقيقة'),
        'الملخص 05: ' + format_count(total + 5, 'ملف'),
        'الإخفاء 06: ' + format_count(total + 6, 'سطر'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'التوسيع 00: ' + format_count(total + 0, 'سطر'),
        'الإخفاء 01: ' + format_count(total + 1, 'ملف'),
        'الاسترجاع 02: ' + format_count(total + 2, 'رسالة'),
        'الإخفاء 03: ' + format_count(total + 3, 'سطر'),
        'الملخص 04: ' + format_count(total + 4, 'بطاقة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'التأكيد 00: ' + format_count(total + 0, 'ملف'),
        'العرض 01: ' + format_count(total + 1, 'رسالة'),
        'الإخفاء 02: ' + format_count(total + 2, 'مهمة'),
        'الفرز 03: ' + format_count(total + 3, 'تنبيه'),
        'الحالة 04: ' + format_count(total + 4, 'سطر'),
        'الفرز 05: ' + format_count(total + 5, 'ملف'),
        'الملخص 06: ' + format_count(total + 6, 'مهمة'),
        'الإخفاء 07: ' + format_count(total + 7, 'مهمة'),
        'فشل 08: ' + format_count(total + 8, 'تنبيه'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'المزيد 00: ' + format_count(total + 0, 'بطاقة'),
        'التراجع 01: ' + format_count(total + 1, 'أمر'),
        'التأكيد 02: ' + format_count(total + 2, 'تنبيه'),
        'العرض 03: ' + format_count(total + 3, 'بطاقة'),
        'التأكيد 04: ' + format_count(total + 4, 'تنبيه'),
        'الاسترجاع 05: ' + format_count(total + 5, 'دقيقة'),
        'تم 06: ' + format_count(total + 6, 'تنبيه'),
        'تم 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'Palette_cmdRunner00Card', 'Palette_cmdRunner01Card', 'Palette_cmdRunner02Card', '_report_runner_001', '_report_runner_002', '_report_runner_003', '_report_runner_004', '_report_runner_005', '_report_runner_006', '_report_runner_007', '_report_runner_008', '_report_runner_009', '_report_runner_010', '_report_runner_011', '_report_runner_012', '_report_runner_013', '_report_runner_014', '_report_runner_015', '_report_runner_016', '_report_runner_017', '_report_runner_018', '_report_runner_019', '_report_runner_020', '_report_runner_021', '_report_runner_022', '_report_runner_023', '_report_runner_024', '_report_runner_025', '_report_runner_026', '_report_runner_027']
