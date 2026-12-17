# -*- coding: utf-8 -*-
"""مكونات واجهة التأهيل الأول — حزمة tips رقم 17.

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
DEFAULTS = {'العرض': 60, 'التفاصيل': 66, 'الحفظ': 48, 'الاسترجاع': 23}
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


class OnboardingTips00Card(QFrame):
    """بطاقة التأهيل الأول — tips، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التأهيل الأول · tips 17 · أقل'):
        super().__init__(parent)
        self.setObjectName('luna_gen_onboarding_tips_17_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'tips'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_onboarding_tips_17_00_header')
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


class OnboardingTips01Card(QFrame):
    """بطاقة التأهيل الأول — tips، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التأهيل الأول · tips 17 · الحالة'):
        super().__init__(parent)
        self.setObjectName('luna_gen_onboarding_tips_17_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'tips'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_onboarding_tips_17_01_header')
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


class OnboardingTips02Card(QFrame):
    """بطاقة التأهيل الأول — tips، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التأهيل الأول · tips 17 · فشل'):
        super().__init__(parent)
        self.setObjectName('luna_gen_onboarding_tips_17_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'tips'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_onboarding_tips_17_02_header')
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



def _report_tips_001(entries=None):
    """تقرير حتمي 001 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'سطر'),
        'الحفظ 01: ' + format_count(total + 1, 'بطاقة'),
        'تم 02: ' + format_count(total + 2, 'ملف'),
        'المسح 03: ' + format_count(total + 3, 'دقيقة'),
        'التصفية 04: ' + format_count(total + 4, 'مهمة'),
        'تم 05: ' + format_count(total + 5, 'بطاقة'),
        'التأكيد 06: ' + format_count(total + 6, 'مهمة'),
        'الاسترجاع 07: ' + format_count(total + 7, 'مهمة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_002(entries=None):
    """تقرير حتمي 002 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'سطر'),
        'البحث 01: ' + format_count(total + 1, 'ملف'),
        'أقل 02: ' + format_count(total + 2, 'رسالة'),
        'الإخفاء 03: ' + format_count(total + 3, 'دقيقة'),
        'الحالة 04: ' + format_count(total + 4, 'بطاقة'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_003(entries=None):
    """تقرير حتمي 003 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'ملف'),
        'الإخفاء 01: ' + format_count(total + 1, 'تنبيه'),
        'التوسيع 02: ' + format_count(total + 2, 'ملف'),
        'تم 03: ' + format_count(total + 3, 'أمر'),
        'الطي 04: ' + format_count(total + 4, 'أمر'),
        'الترتيب 05: ' + format_count(total + 5, 'بطاقة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_004(entries=None):
    """تقرير حتمي 004 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'تنبيه'),
        'الفرز 01: ' + format_count(total + 1, 'أمر'),
        'التصفية 02: ' + format_count(total + 2, 'رسالة'),
        'الإجراء 03: ' + format_count(total + 3, 'دقيقة'),
        'المسح 04: ' + format_count(total + 4, 'مهمة'),
        'التوسيع 05: ' + format_count(total + 5, 'بطاقة'),
        'الملخص 06: ' + format_count(total + 6, 'مهمة'),
        'التصفية 07: ' + format_count(total + 7, 'ملف'),
        'العرض 08: ' + format_count(total + 8, 'تنبيه'),
        'التوسيع 09: ' + format_count(total + 9, 'بطاقة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_005(entries=None):
    """تقرير حتمي 005 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'ملف'),
        'الإخفاء 01: ' + format_count(total + 1, 'تنبيه'),
        'الملخص 02: ' + format_count(total + 2, 'ملف'),
        'البحث 03: ' + format_count(total + 3, 'رسالة'),
        'الفرز 04: ' + format_count(total + 4, 'بطاقة'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'مهمة'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_006(entries=None):
    """تقرير حتمي 006 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'مهمة'),
        'تم 01: ' + format_count(total + 1, 'أمر'),
        'المزيد 02: ' + format_count(total + 2, 'مهمة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'ملف'),
        'الاسترجاع 04: ' + format_count(total + 4, 'بطاقة'),
        'الإخفاء 05: ' + format_count(total + 5, 'تنبيه'),
        'التفاصيل 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_007(entries=None):
    """تقرير حتمي 007 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'ملف'),
        'الحفظ 01: ' + format_count(total + 1, 'دقيقة'),
        'فشل 02: ' + format_count(total + 2, 'مهمة'),
        'التراجع 03: ' + format_count(total + 3, 'ملف'),
        'العرض 04: ' + format_count(total + 4, 'بطاقة'),
        'الإجراء 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_008(entries=None):
    """تقرير حتمي 008 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'بطاقة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'بطاقة'),
        'الملخص 02: ' + format_count(total + 2, 'أمر'),
        'الحالة 03: ' + format_count(total + 3, 'رسالة'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'بطاقة'),
        'التوسيع 05: ' + format_count(total + 5, 'ملف'),
        'التحديث 06: ' + format_count(total + 6, 'رسالة'),
        'الحالة 07: ' + format_count(total + 7, 'مهمة'),
        'الاسترجاع 08: ' + format_count(total + 8, 'ملف'),
        'الطي 09: ' + format_count(total + 9, 'بطاقة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_009(entries=None):
    """تقرير حتمي 009 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'ملف'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'بطاقة'),
        'التفاصيل 02: ' + format_count(total + 2, 'تنبيه'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'ملف'),
        'البحث 04: ' + format_count(total + 4, 'دقيقة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_010(entries=None):
    """تقرير حتمي 010 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'ملف'),
        'العرض 01: ' + format_count(total + 1, 'دقيقة'),
        'فشل 02: ' + format_count(total + 2, 'دقيقة'),
        'التصفية 03: ' + format_count(total + 3, 'أمر'),
        'التأكيد 04: ' + format_count(total + 4, 'مهمة'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'رسالة'),
        'المزيد 06: ' + format_count(total + 6, 'أمر'),
        'الإجراء 07: ' + format_count(total + 7, 'دقيقة'),
        'بانتظار المراجعة 08: ' + format_count(total + 8, 'ملف'),
        'الاسترجاع 09: ' + format_count(total + 9, 'ملف'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_011(entries=None):
    """تقرير حتمي 011 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'سطر'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'ملف'),
        'الحالة 02: ' + format_count(total + 2, 'أمر'),
        'الطي 03: ' + format_count(total + 3, 'ملف'),
        'الإجراء 04: ' + format_count(total + 4, 'سطر'),
        'التراجع 05: ' + format_count(total + 5, 'رسالة'),
        'الاسترجاع 06: ' + format_count(total + 6, 'مهمة'),
        'الطي 07: ' + format_count(total + 7, 'ملف'),
        'المزيد 08: ' + format_count(total + 8, 'ملف'),
        'أقل 09: ' + format_count(total + 9, 'تنبيه'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_012(entries=None):
    """تقرير حتمي 012 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'بطاقة'),
        'العرض 01: ' + format_count(total + 1, 'أمر'),
        'الطي 02: ' + format_count(total + 2, 'سطر'),
        'الترتيب 03: ' + format_count(total + 3, 'بطاقة'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_013(entries=None):
    """تقرير حتمي 013 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'دقيقة'),
        'الفرز 01: ' + format_count(total + 1, 'سطر'),
        'الطي 02: ' + format_count(total + 2, 'مهمة'),
        'الإخفاء 03: ' + format_count(total + 3, 'رسالة'),
        'المزيد 04: ' + format_count(total + 4, 'تنبيه'),
        'الترتيب 05: ' + format_count(total + 5, 'سطر'),
        'الطي 06: ' + format_count(total + 6, 'بطاقة'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'سطر'),
        'التراجع 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_014(entries=None):
    """تقرير حتمي 014 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'ملف'),
        'التحديث 01: ' + format_count(total + 1, 'أمر'),
        'أقل 02: ' + format_count(total + 2, 'سطر'),
        'الإجراء 03: ' + format_count(total + 3, 'أمر'),
        'الطي 04: ' + format_count(total + 4, 'دقيقة'),
        'التحديث 05: ' + format_count(total + 5, 'تنبيه'),
        'الإجراء 06: ' + format_count(total + 6, 'دقيقة'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'رسالة'),
        'أقل 08: ' + format_count(total + 8, 'أمر'),
        'أقل 09: ' + format_count(total + 9, 'أمر'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_015(entries=None):
    """تقرير حتمي 015 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'دقيقة'),
        'تم 01: ' + format_count(total + 1, 'تنبيه'),
        'البحث 02: ' + format_count(total + 2, 'سطر'),
        'الترتيب 03: ' + format_count(total + 3, 'ملف'),
        'أقل 04: ' + format_count(total + 4, 'بطاقة'),
        'تم 05: ' + format_count(total + 5, 'سطر'),
        'التصفية 06: ' + format_count(total + 6, 'تنبيه'),
        'أقل 07: ' + format_count(total + 7, 'سطر'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_016(entries=None):
    """تقرير حتمي 016 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'دقيقة'),
        'الإخفاء 01: ' + format_count(total + 1, 'تنبيه'),
        'أقل 02: ' + format_count(total + 2, 'سطر'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'بطاقة'),
        'الإجراء 04: ' + format_count(total + 4, 'بطاقة'),
        'الحفظ 05: ' + format_count(total + 5, 'بطاقة'),
        'التأكيد 06: ' + format_count(total + 6, 'رسالة'),
        'التصفية 07: ' + format_count(total + 7, 'أمر'),
        'المسح 08: ' + format_count(total + 8, 'مهمة'),
        'المسح 09: ' + format_count(total + 9, 'مهمة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_017(entries=None):
    """تقرير حتمي 017 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'أمر'),
        'الترتيب 01: ' + format_count(total + 1, 'رسالة'),
        'العرض 02: ' + format_count(total + 2, 'أمر'),
        'الإخفاء 03: ' + format_count(total + 3, 'ملف'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_018(entries=None):
    """تقرير حتمي 018 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'رسالة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'مهمة'),
        'المسح 02: ' + format_count(total + 2, 'ملف'),
        'الطي 03: ' + format_count(total + 3, 'دقيقة'),
        'أقل 04: ' + format_count(total + 4, 'أمر'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'رسالة'),
        'التحديث 06: ' + format_count(total + 6, 'أمر'),
        'التفاصيل 07: ' + format_count(total + 7, 'ملف'),
        'الاسترجاع 08: ' + format_count(total + 8, 'تنبيه'),
        'الفرز 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_019(entries=None):
    """تقرير حتمي 019 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'سطر'),
        'التصفية 01: ' + format_count(total + 1, 'بطاقة'),
        'التأكيد 02: ' + format_count(total + 2, 'سطر'),
        'الفرز 03: ' + format_count(total + 3, 'مهمة'),
        'التصفية 04: ' + format_count(total + 4, 'بطاقة'),
        'الملخص 05: ' + format_count(total + 5, 'أمر'),
        'العرض 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_020(entries=None):
    """تقرير حتمي 020 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'سطر'),
        'أقل 01: ' + format_count(total + 1, 'ملف'),
        'الحالة 02: ' + format_count(total + 2, 'أمر'),
        'التراجع 03: ' + format_count(total + 3, 'بطاقة'),
        'المسح 04: ' + format_count(total + 4, 'ملف'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'أمر'),
        'التحديث 06: ' + format_count(total + 6, 'ملف'),
        'الاسترجاع 07: ' + format_count(total + 7, 'دقيقة'),
        'الإخفاء 08: ' + format_count(total + 8, 'تنبيه'),
        'الطي 09: ' + format_count(total + 9, 'أمر'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_021(entries=None):
    """تقرير حتمي 021 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'دقيقة'),
        'الإخفاء 01: ' + format_count(total + 1, 'أمر'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'بطاقة'),
        'الإجراء 03: ' + format_count(total + 3, 'بطاقة'),
        'الحالة 04: ' + format_count(total + 4, 'رسالة'),
        'الإخفاء 05: ' + format_count(total + 5, 'دقيقة'),
        'التأكيد 06: ' + format_count(total + 6, 'بطاقة'),
        'أقل 07: ' + format_count(total + 7, 'تنبيه'),
        'المزيد 08: ' + format_count(total + 8, 'ملف'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_022(entries=None):
    """تقرير حتمي 022 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'تنبيه'),
        'التفاصيل 01: ' + format_count(total + 1, 'ملف'),
        'الاسترجاع 02: ' + format_count(total + 2, 'سطر'),
        'التصفية 03: ' + format_count(total + 3, 'دقيقة'),
        'المسح 04: ' + format_count(total + 4, 'سطر'),
        'التأكيد 05: ' + format_count(total + 5, 'تنبيه'),
        'الحفظ 06: ' + format_count(total + 6, 'تنبيه'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_023(entries=None):
    """تقرير حتمي 023 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'ملف'),
        'تم 01: ' + format_count(total + 1, 'بطاقة'),
        'الطي 02: ' + format_count(total + 2, 'مهمة'),
        'المسح 03: ' + format_count(total + 3, 'مهمة'),
        'المسح 04: ' + format_count(total + 4, 'ملف'),
        'التفاصيل 05: ' + format_count(total + 5, 'أمر'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_024(entries=None):
    """تقرير حتمي 024 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'دقيقة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'دقيقة'),
        'الحفظ 02: ' + format_count(total + 2, 'أمر'),
        'التحديث 03: ' + format_count(total + 3, 'مهمة'),
        'الحالة 04: ' + format_count(total + 4, 'دقيقة'),
        'الإخفاء 05: ' + format_count(total + 5, 'سطر'),
        'التصفية 06: ' + format_count(total + 6, 'ملف'),
        'التصفية 07: ' + format_count(total + 7, 'أمر'),
        'التفاصيل 08: ' + format_count(total + 8, 'بطاقة'),
        'المسح 09: ' + format_count(total + 9, 'ملف'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_025(entries=None):
    """تقرير حتمي 025 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'دقيقة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'ملف'),
        'الحفظ 02: ' + format_count(total + 2, 'رسالة'),
        'التأكيد 03: ' + format_count(total + 3, 'بطاقة'),
        'المسح 04: ' + format_count(total + 4, 'بطاقة'),
        'الملخص 05: ' + format_count(total + 5, 'دقيقة'),
        'التراجع 06: ' + format_count(total + 6, 'بطاقة'),
        'المسح 07: ' + format_count(total + 7, 'رسالة'),
        'التأكيد 08: ' + format_count(total + 8, 'رسالة'),
        'العرض 09: ' + format_count(total + 9, 'تنبيه'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_tips_026(entries=None):
    """تقرير حتمي 026 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'مهمة'),
        'الفرز 01: ' + format_count(total + 1, 'مهمة'),
        'فشل 02: ' + format_count(total + 2, 'بطاقة'),
        'أقل 03: ' + format_count(total + 3, 'دقيقة'),
        'الفرز 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'OnboardingTips00Card', 'OnboardingTips01Card', 'OnboardingTips02Card', '_report_tips_001', '_report_tips_002', '_report_tips_003', '_report_tips_004', '_report_tips_005', '_report_tips_006', '_report_tips_007', '_report_tips_008', '_report_tips_009', '_report_tips_010', '_report_tips_011', '_report_tips_012', '_report_tips_013', '_report_tips_014', '_report_tips_015', '_report_tips_016', '_report_tips_017', '_report_tips_018', '_report_tips_019', '_report_tips_020', '_report_tips_021', '_report_tips_022', '_report_tips_023', '_report_tips_024', '_report_tips_025', '_report_tips_026']
