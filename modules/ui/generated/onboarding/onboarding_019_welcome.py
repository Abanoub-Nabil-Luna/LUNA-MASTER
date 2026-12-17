# -*- coding: utf-8 -*-
"""مكونات واجهة التأهيل الأول — حزمة welcome رقم 19.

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
DEFAULTS = {'التفاصيل': 33, 'التراجع': 75, 'المسح': 93, 'الملخص': 79, 'التصفية': 5, 'التحديث': 11, 'الفرز': 3}
LABELS = {'action': 'بانتظار المراجعة', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'بطاقة'}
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


class OnboardingWelcome00Card(QFrame):
    """بطاقة التأهيل الأول — welcome، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التأهيل الأول · welcome 19 · بانتظار المراجعة'):
        super().__init__(parent)
        self.setObjectName('luna_gen_onboarding_welcome_19_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'welcome'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_onboarding_welcome_19_00_header')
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


class OnboardingWelcome01Card(QFrame):
    """بطاقة التأهيل الأول — welcome، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التأهيل الأول · welcome 19 · جارٍ التنفيذ'):
        super().__init__(parent)
        self.setObjectName('luna_gen_onboarding_welcome_19_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'welcome'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_onboarding_welcome_19_01_header')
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


class OnboardingWelcome02Card(QFrame):
    """بطاقة التأهيل الأول — welcome، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التأهيل الأول · welcome 19 · الاسترجاع'):
        super().__init__(parent)
        self.setObjectName('luna_gen_onboarding_welcome_19_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'welcome'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_onboarding_welcome_19_02_header')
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



def _report_welcome_001(entries=None):
    """تقرير حتمي 001 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'أمر'),
        'الحفظ 01: ' + format_count(total + 1, 'سطر'),
        'الملخص 02: ' + format_count(total + 2, 'مهمة'),
        'الإخفاء 03: ' + format_count(total + 3, 'تنبيه'),
        'التأكيد 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_002(entries=None):
    """تقرير حتمي 002 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'مهمة'),
        'التوسيع 01: ' + format_count(total + 1, 'سطر'),
        'الترتيب 02: ' + format_count(total + 2, 'مهمة'),
        'الملخص 03: ' + format_count(total + 3, 'ملف'),
        'التأكيد 04: ' + format_count(total + 4, 'سطر'),
        'التحديث 05: ' + format_count(total + 5, 'ملف'),
        'التوسيع 06: ' + format_count(total + 6, 'رسالة'),
        'التوسيع 07: ' + format_count(total + 7, 'أمر'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_003(entries=None):
    """تقرير حتمي 003 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'دقيقة'),
        'الاسترجاع 01: ' + format_count(total + 1, 'أمر'),
        'الفرز 02: ' + format_count(total + 2, 'رسالة'),
        'الحفظ 03: ' + format_count(total + 3, 'رسالة'),
        'التوسيع 04: ' + format_count(total + 4, 'أمر'),
        'الفرز 05: ' + format_count(total + 5, 'بطاقة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_004(entries=None):
    """تقرير حتمي 004 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'سطر'),
        'التوسيع 01: ' + format_count(total + 1, 'سطر'),
        'الطي 02: ' + format_count(total + 2, 'رسالة'),
        'فشل 03: ' + format_count(total + 3, 'دقيقة'),
        'تم 04: ' + format_count(total + 4, 'تنبيه'),
        'البحث 05: ' + format_count(total + 5, 'مهمة'),
        'التحديث 06: ' + format_count(total + 6, 'دقيقة'),
        'الطي 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_005(entries=None):
    """تقرير حتمي 005 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'بطاقة'),
        'الفرز 01: ' + format_count(total + 1, 'تنبيه'),
        'أقل 02: ' + format_count(total + 2, 'ملف'),
        'الفرز 03: ' + format_count(total + 3, 'سطر'),
        'التحديث 04: ' + format_count(total + 4, 'أمر'),
        'تم 05: ' + format_count(total + 5, 'أمر'),
        'الحالة 06: ' + format_count(total + 6, 'سطر'),
        'التوسيع 07: ' + format_count(total + 7, 'رسالة'),
        'البحث 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_006(entries=None):
    """تقرير حتمي 006 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'مهمة'),
        'البحث 01: ' + format_count(total + 1, 'دقيقة'),
        'الترتيب 02: ' + format_count(total + 2, 'أمر'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'رسالة'),
        'أقل 04: ' + format_count(total + 4, 'رسالة'),
        'الاسترجاع 05: ' + format_count(total + 5, 'بطاقة'),
        'الترتيب 06: ' + format_count(total + 6, 'بطاقة'),
        'التحديث 07: ' + format_count(total + 7, 'رسالة'),
        'الحفظ 08: ' + format_count(total + 8, 'أمر'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_007(entries=None):
    """تقرير حتمي 007 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'بطاقة'),
        'فشل 01: ' + format_count(total + 1, 'رسالة'),
        'الفرز 02: ' + format_count(total + 2, 'ملف'),
        'الترتيب 03: ' + format_count(total + 3, 'مهمة'),
        'البحث 04: ' + format_count(total + 4, 'تنبيه'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_008(entries=None):
    """تقرير حتمي 008 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'دقيقة'),
        'فشل 01: ' + format_count(total + 1, 'ملف'),
        'التأكيد 02: ' + format_count(total + 2, 'رسالة'),
        'الترتيب 03: ' + format_count(total + 3, 'سطر'),
        'الترتيب 04: ' + format_count(total + 4, 'ملف'),
        'المزيد 05: ' + format_count(total + 5, 'بطاقة'),
        'التوسيع 06: ' + format_count(total + 6, 'تنبيه'),
        'تم 07: ' + format_count(total + 7, 'ملف'),
        'الفرز 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_009(entries=None):
    """تقرير حتمي 009 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'رسالة'),
        'التراجع 01: ' + format_count(total + 1, 'تنبيه'),
        'البحث 02: ' + format_count(total + 2, 'مهمة'),
        'المسح 03: ' + format_count(total + 3, 'مهمة'),
        'أقل 04: ' + format_count(total + 4, 'ملف'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_010(entries=None):
    """تقرير حتمي 010 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'دقيقة'),
        'التأكيد 01: ' + format_count(total + 1, 'مهمة'),
        'الإجراء 02: ' + format_count(total + 2, 'رسالة'),
        'التفاصيل 03: ' + format_count(total + 3, 'دقيقة'),
        'التوسيع 04: ' + format_count(total + 4, 'رسالة'),
        'التصفية 05: ' + format_count(total + 5, 'تنبيه'),
        'الفرز 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_011(entries=None):
    """تقرير حتمي 011 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'بطاقة'),
        'التوسيع 01: ' + format_count(total + 1, 'رسالة'),
        'التصفية 02: ' + format_count(total + 2, 'رسالة'),
        'التوسيع 03: ' + format_count(total + 3, 'تنبيه'),
        'أقل 04: ' + format_count(total + 4, 'سطر'),
        'التأكيد 05: ' + format_count(total + 5, 'رسالة'),
        'التأكيد 06: ' + format_count(total + 6, 'أمر'),
        'تم 07: ' + format_count(total + 7, 'ملف'),
        'تم 08: ' + format_count(total + 8, 'مهمة'),
        'التحديث 09: ' + format_count(total + 9, 'دقيقة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_012(entries=None):
    """تقرير حتمي 012 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'مهمة'),
        'المزيد 01: ' + format_count(total + 1, 'تنبيه'),
        'الحفظ 02: ' + format_count(total + 2, 'ملف'),
        'التأكيد 03: ' + format_count(total + 3, 'رسالة'),
        'المسح 04: ' + format_count(total + 4, 'ملف'),
        'الملخص 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_013(entries=None):
    """تقرير حتمي 013 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'سطر'),
        'الملخص 01: ' + format_count(total + 1, 'بطاقة'),
        'تم 02: ' + format_count(total + 2, 'سطر'),
        'التوسيع 03: ' + format_count(total + 3, 'سطر'),
        'العرض 04: ' + format_count(total + 4, 'بطاقة'),
        'أقل 05: ' + format_count(total + 5, 'أمر'),
        'الإخفاء 06: ' + format_count(total + 6, 'تنبيه'),
        'الطي 07: ' + format_count(total + 7, 'دقيقة'),
        'الفرز 08: ' + format_count(total + 8, 'مهمة'),
        'المسح 09: ' + format_count(total + 9, 'ملف'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_014(entries=None):
    """تقرير حتمي 014 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'ملف'),
        'فشل 01: ' + format_count(total + 1, 'أمر'),
        'التوسيع 02: ' + format_count(total + 2, 'تنبيه'),
        'المسح 03: ' + format_count(total + 3, 'رسالة'),
        'الإجراء 04: ' + format_count(total + 4, 'سطر'),
        'التوسيع 05: ' + format_count(total + 5, 'بطاقة'),
        'المسح 06: ' + format_count(total + 6, 'سطر'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_015(entries=None):
    """تقرير حتمي 015 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'دقيقة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'رسالة'),
        'فشل 02: ' + format_count(total + 2, 'دقيقة'),
        'الإخفاء 03: ' + format_count(total + 3, 'تنبيه'),
        'التفاصيل 04: ' + format_count(total + 4, 'بطاقة'),
        'العرض 05: ' + format_count(total + 5, 'سطر'),
        'المسح 06: ' + format_count(total + 6, 'سطر'),
        'الإخفاء 07: ' + format_count(total + 7, 'مهمة'),
        'التأكيد 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_016(entries=None):
    """تقرير حتمي 016 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'أمر'),
        'التحديث 01: ' + format_count(total + 1, 'مهمة'),
        'التحديث 02: ' + format_count(total + 2, 'ملف'),
        'الحالة 03: ' + format_count(total + 3, 'بطاقة'),
        'التصفية 04: ' + format_count(total + 4, 'رسالة'),
        'التحديث 05: ' + format_count(total + 5, 'أمر'),
        'أقل 06: ' + format_count(total + 6, 'سطر'),
        'الإخفاء 07: ' + format_count(total + 7, 'بطاقة'),
        'الحالة 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_017(entries=None):
    """تقرير حتمي 017 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'مهمة'),
        'الترتيب 01: ' + format_count(total + 1, 'رسالة'),
        'الإخفاء 02: ' + format_count(total + 2, 'تنبيه'),
        'الترتيب 03: ' + format_count(total + 3, 'مهمة'),
        'البحث 04: ' + format_count(total + 4, 'أمر'),
        'الطي 05: ' + format_count(total + 5, 'أمر'),
        'فشل 06: ' + format_count(total + 6, 'ملف'),
        'الإخفاء 07: ' + format_count(total + 7, 'مهمة'),
        'الحفظ 08: ' + format_count(total + 8, 'رسالة'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_018(entries=None):
    """تقرير حتمي 018 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'ملف'),
        'المزيد 01: ' + format_count(total + 1, 'بطاقة'),
        'المسح 02: ' + format_count(total + 2, 'مهمة'),
        'الطي 03: ' + format_count(total + 3, 'أمر'),
        'الحفظ 04: ' + format_count(total + 4, 'بطاقة'),
        'التراجع 05: ' + format_count(total + 5, 'ملف'),
        'الحالة 06: ' + format_count(total + 6, 'دقيقة'),
        'الحالة 07: ' + format_count(total + 7, 'تنبيه'),
        'الإخفاء 08: ' + format_count(total + 8, 'دقيقة'),
        'بانتظار المراجعة 09: ' + format_count(total + 9, 'ملف'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_019(entries=None):
    """تقرير حتمي 019 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'دقيقة'),
        'الاسترجاع 01: ' + format_count(total + 1, 'سطر'),
        'الطي 02: ' + format_count(total + 2, 'رسالة'),
        'التصفية 03: ' + format_count(total + 3, 'مهمة'),
        'تم 04: ' + format_count(total + 4, 'دقيقة'),
        'الترتيب 05: ' + format_count(total + 5, 'دقيقة'),
        'الحفظ 06: ' + format_count(total + 6, 'سطر'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_020(entries=None):
    """تقرير حتمي 020 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'ملف'),
        'فشل 01: ' + format_count(total + 1, 'أمر'),
        'أقل 02: ' + format_count(total + 2, 'مهمة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'ملف'),
        'العرض 04: ' + format_count(total + 4, 'سطر'),
        'التراجع 05: ' + format_count(total + 5, 'أمر'),
        'التراجع 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_021(entries=None):
    """تقرير حتمي 021 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'رسالة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'بطاقة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'أمر'),
        'الحفظ 03: ' + format_count(total + 3, 'تنبيه'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_022(entries=None):
    """تقرير حتمي 022 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'رسالة'),
        'فشل 01: ' + format_count(total + 1, 'دقيقة'),
        'التحديث 02: ' + format_count(total + 2, 'أمر'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'تنبيه'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_023(entries=None):
    """تقرير حتمي 023 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'تنبيه'),
        'الإخفاء 01: ' + format_count(total + 1, 'بطاقة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'رسالة'),
        'التأكيد 03: ' + format_count(total + 3, 'رسالة'),
        'الترتيب 04: ' + format_count(total + 4, 'تنبيه'),
        'التحديث 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_024(entries=None):
    """تقرير حتمي 024 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'بطاقة'),
        'الفرز 01: ' + format_count(total + 1, 'بطاقة'),
        'المسح 02: ' + format_count(total + 2, 'مهمة'),
        'البحث 03: ' + format_count(total + 3, 'أمر'),
        'الفرز 04: ' + format_count(total + 4, 'ملف'),
        'البحث 05: ' + format_count(total + 5, 'بطاقة'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'دقيقة'),
        'الملخص 07: ' + format_count(total + 7, 'دقيقة'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_025(entries=None):
    """تقرير حتمي 025 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'دقيقة'),
        'المسح 01: ' + format_count(total + 1, 'بطاقة'),
        'أقل 02: ' + format_count(total + 2, 'رسالة'),
        'البحث 03: ' + format_count(total + 3, 'سطر'),
        'التأكيد 04: ' + format_count(total + 4, 'أمر'),
        'الإخفاء 05: ' + format_count(total + 5, 'تنبيه'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'أمر'),
        'العرض 07: ' + format_count(total + 7, 'ملف'),
        'المسح 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_026(entries=None):
    """تقرير حتمي 026 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'دقيقة'),
        'الترتيب 01: ' + format_count(total + 1, 'ملف'),
        'التراجع 02: ' + format_count(total + 2, 'رسالة'),
        'البحث 03: ' + format_count(total + 3, 'تنبيه'),
        'الطي 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_welcome_027(entries=None):
    """تقرير حتمي 027 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'سطر'),
        'الملخص 01: ' + format_count(total + 1, 'مهمة'),
        'التأكيد 02: ' + format_count(total + 2, 'سطر'),
        'المزيد 03: ' + format_count(total + 3, 'بطاقة'),
        'العرض 04: ' + format_count(total + 4, 'ملف'),
        'الطي 05: ' + format_count(total + 5, 'ملف'),
        'التصفية 06: ' + format_count(total + 6, 'ملف'),
        'فشل 07: ' + format_count(total + 7, 'أمر'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'OnboardingWelcome00Card', 'OnboardingWelcome01Card', 'OnboardingWelcome02Card', '_report_welcome_001', '_report_welcome_002', '_report_welcome_003', '_report_welcome_004', '_report_welcome_005', '_report_welcome_006', '_report_welcome_007', '_report_welcome_008', '_report_welcome_009', '_report_welcome_010', '_report_welcome_011', '_report_welcome_012', '_report_welcome_013', '_report_welcome_014', '_report_welcome_015', '_report_welcome_016', '_report_welcome_017', '_report_welcome_018', '_report_welcome_019', '_report_welcome_020', '_report_welcome_021', '_report_welcome_022', '_report_welcome_023', '_report_welcome_024', '_report_welcome_025', '_report_welcome_026', '_report_welcome_027']
