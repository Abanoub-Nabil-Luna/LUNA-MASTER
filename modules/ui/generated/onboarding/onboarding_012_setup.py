# -*- coding: utf-8 -*-
"""مكونات واجهة التأهيل الأول — حزمة setup رقم 12.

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
DEFAULTS = {'البحث': 71, 'الترتيب': 91, 'العرض': 9, 'أقل': 73}
LABELS = {'action': 'التصفية', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'بطاقة'}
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


class OnboardingSetup00Card(QFrame):
    """بطاقة التأهيل الأول — setup، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التأهيل الأول · setup 12 · فشل'):
        super().__init__(parent)
        self.setObjectName('luna_gen_onboarding_setup_12_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'setup'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_onboarding_setup_12_00_header')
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


class OnboardingSetup01Card(QFrame):
    """بطاقة التأهيل الأول — setup، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التأهيل الأول · setup 12 · البحث'):
        super().__init__(parent)
        self.setObjectName('luna_gen_onboarding_setup_12_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'setup'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_onboarding_setup_12_01_header')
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


class OnboardingSetup02Card(QFrame):
    """بطاقة التأهيل الأول — setup، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التأهيل الأول · setup 12 · الطي'):
        super().__init__(parent)
        self.setObjectName('luna_gen_onboarding_setup_12_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'setup'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_onboarding_setup_12_02_header')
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



def _report_setup_001(entries=None):
    """تقرير حتمي 001 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'أمر'),
        'الملخص 01: ' + format_count(total + 1, 'بطاقة'),
        'التصفية 02: ' + format_count(total + 2, 'رسالة'),
        'التحديث 03: ' + format_count(total + 3, 'تنبيه'),
        'التفاصيل 04: ' + format_count(total + 4, 'تنبيه'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_002(entries=None):
    """تقرير حتمي 002 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'رسالة'),
        'الاسترجاع 01: ' + format_count(total + 1, 'أمر'),
        'فشل 02: ' + format_count(total + 2, 'سطر'),
        'الاسترجاع 03: ' + format_count(total + 3, 'أمر'),
        'التوسيع 04: ' + format_count(total + 4, 'ملف'),
        'الإخفاء 05: ' + format_count(total + 5, 'بطاقة'),
        'الاسترجاع 06: ' + format_count(total + 6, 'تنبيه'),
        'تم 07: ' + format_count(total + 7, 'تنبيه'),
        'الحالة 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_003(entries=None):
    """تقرير حتمي 003 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'مهمة'),
        'التفاصيل 01: ' + format_count(total + 1, 'أمر'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'دقيقة'),
        'الحالة 03: ' + format_count(total + 3, 'تنبيه'),
        'الفرز 04: ' + format_count(total + 4, 'بطاقة'),
        'تم 05: ' + format_count(total + 5, 'ملف'),
        'الحالة 06: ' + format_count(total + 6, 'تنبيه'),
        'الاسترجاع 07: ' + format_count(total + 7, 'مهمة'),
        'التوسيع 08: ' + format_count(total + 8, 'دقيقة'),
        'فشل 09: ' + format_count(total + 9, 'مهمة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_004(entries=None):
    """تقرير حتمي 004 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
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
        'فشل 02: ' + format_count(total + 2, 'مهمة'),
        'الحالة 03: ' + format_count(total + 3, 'ملف'),
        'العرض 04: ' + format_count(total + 4, 'بطاقة'),
        'تم 05: ' + format_count(total + 5, 'سطر'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'بطاقة'),
        'التصفية 07: ' + format_count(total + 7, 'سطر'),
        'التوسيع 08: ' + format_count(total + 8, 'تنبيه'),
        'الحفظ 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_005(entries=None):
    """تقرير حتمي 005 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'تنبيه'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'تنبيه'),
        'التصفية 02: ' + format_count(total + 2, 'مهمة'),
        'التوسيع 03: ' + format_count(total + 3, 'بطاقة'),
        'فشل 04: ' + format_count(total + 4, 'دقيقة'),
        'العرض 05: ' + format_count(total + 5, 'رسالة'),
        'المزيد 06: ' + format_count(total + 6, 'أمر'),
        'العرض 07: ' + format_count(total + 7, 'دقيقة'),
        'العرض 08: ' + format_count(total + 8, 'تنبيه'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_006(entries=None):
    """تقرير حتمي 006 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'أمر'),
        'أقل 01: ' + format_count(total + 1, 'تنبيه'),
        'الحفظ 02: ' + format_count(total + 2, 'تنبيه'),
        'التراجع 03: ' + format_count(total + 3, 'رسالة'),
        'التصفية 04: ' + format_count(total + 4, 'أمر'),
        'تم 05: ' + format_count(total + 5, 'بطاقة'),
        'الطي 06: ' + format_count(total + 6, 'مهمة'),
        'الترتيب 07: ' + format_count(total + 7, 'دقيقة'),
        'أقل 08: ' + format_count(total + 8, 'أمر'),
        'التحديث 09: ' + format_count(total + 9, 'تنبيه'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_007(entries=None):
    """تقرير حتمي 007 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'أمر'),
        'الطي 01: ' + format_count(total + 1, 'بطاقة'),
        'التراجع 02: ' + format_count(total + 2, 'أمر'),
        'الحالة 03: ' + format_count(total + 3, 'بطاقة'),
        'الإجراء 04: ' + format_count(total + 4, 'دقيقة'),
        'الترتيب 05: ' + format_count(total + 5, 'بطاقة'),
        'الترتيب 06: ' + format_count(total + 6, 'أمر'),
        'الإخفاء 07: ' + format_count(total + 7, 'بطاقة'),
        'العرض 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_008(entries=None):
    """تقرير حتمي 008 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'دقيقة'),
        'الاسترجاع 01: ' + format_count(total + 1, 'رسالة'),
        'البحث 02: ' + format_count(total + 2, 'رسالة'),
        'التفاصيل 03: ' + format_count(total + 3, 'مهمة'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'مهمة'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'ملف'),
        'الملخص 06: ' + format_count(total + 6, 'مهمة'),
        'فشل 07: ' + format_count(total + 7, 'ملف'),
        'التأكيد 08: ' + format_count(total + 8, 'ملف'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_009(entries=None):
    """تقرير حتمي 009 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'مهمة'),
        'فشل 01: ' + format_count(total + 1, 'مهمة'),
        'البحث 02: ' + format_count(total + 2, 'مهمة'),
        'الحفظ 03: ' + format_count(total + 3, 'بطاقة'),
        'المسح 04: ' + format_count(total + 4, 'رسالة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_010(entries=None):
    """تقرير حتمي 010 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'دقيقة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'بطاقة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'تنبيه'),
        'التراجع 03: ' + format_count(total + 3, 'رسالة'),
        'التحديث 04: ' + format_count(total + 4, 'رسالة'),
        'المزيد 05: ' + format_count(total + 5, 'بطاقة'),
        'البحث 06: ' + format_count(total + 6, 'أمر'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'سطر'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_011(entries=None):
    """تقرير حتمي 011 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'ملف'),
        'فشل 01: ' + format_count(total + 1, 'بطاقة'),
        'فشل 02: ' + format_count(total + 2, 'بطاقة'),
        'الحفظ 03: ' + format_count(total + 3, 'تنبيه'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_012(entries=None):
    """تقرير حتمي 012 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'رسالة'),
        'تم 01: ' + format_count(total + 1, 'مهمة'),
        'الحالة 02: ' + format_count(total + 2, 'دقيقة'),
        'التحديث 03: ' + format_count(total + 3, 'بطاقة'),
        'المسح 04: ' + format_count(total + 4, 'سطر'),
        'أقل 05: ' + format_count(total + 5, 'مهمة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_013(entries=None):
    """تقرير حتمي 013 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'رسالة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'مهمة'),
        'الحالة 02: ' + format_count(total + 2, 'رسالة'),
        'أقل 03: ' + format_count(total + 3, 'رسالة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_014(entries=None):
    """تقرير حتمي 014 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'أمر'),
        'فشل 01: ' + format_count(total + 1, 'تنبيه'),
        'تم 02: ' + format_count(total + 2, 'ملف'),
        'التأكيد 03: ' + format_count(total + 3, 'أمر'),
        'الإجراء 04: ' + format_count(total + 4, 'دقيقة'),
        'التفاصيل 05: ' + format_count(total + 5, 'ملف'),
        'المسح 06: ' + format_count(total + 6, 'أمر'),
        'الاسترجاع 07: ' + format_count(total + 7, 'دقيقة'),
        'التحديث 08: ' + format_count(total + 8, 'مهمة'),
        'الإجراء 09: ' + format_count(total + 9, 'دقيقة'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_015(entries=None):
    """تقرير حتمي 015 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'مهمة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'سطر'),
        'التراجع 02: ' + format_count(total + 2, 'أمر'),
        'التحديث 03: ' + format_count(total + 3, 'أمر'),
        'التفاصيل 04: ' + format_count(total + 4, 'دقيقة'),
        'أقل 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_016(entries=None):
    """تقرير حتمي 016 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'مهمة'),
        'التوسيع 01: ' + format_count(total + 1, 'سطر'),
        'المسح 02: ' + format_count(total + 2, 'ملف'),
        'الحفظ 03: ' + format_count(total + 3, 'رسالة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_017(entries=None):
    """تقرير حتمي 017 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'رسالة'),
        'التحديث 01: ' + format_count(total + 1, 'سطر'),
        'التراجع 02: ' + format_count(total + 2, 'أمر'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'مهمة'),
        'التصفية 04: ' + format_count(total + 4, 'تنبيه'),
        'الإخفاء 05: ' + format_count(total + 5, 'بطاقة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_018(entries=None):
    """تقرير حتمي 018 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'رسالة'),
        'الإخفاء 01: ' + format_count(total + 1, 'ملف'),
        'تم 02: ' + format_count(total + 2, 'سطر'),
        'الإخفاء 03: ' + format_count(total + 3, 'تنبيه'),
        'فشل 04: ' + format_count(total + 4, 'دقيقة'),
        'التحديث 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_019(entries=None):
    """تقرير حتمي 019 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'ملف'),
        'المزيد 01: ' + format_count(total + 1, 'سطر'),
        'العرض 02: ' + format_count(total + 2, 'سطر'),
        'أقل 03: ' + format_count(total + 3, 'ملف'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'ملف'),
        'التصفية 05: ' + format_count(total + 5, 'رسالة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_020(entries=None):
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
        'الاسترجاع 01: ' + format_count(total + 1, 'تنبيه'),
        'التصفية 02: ' + format_count(total + 2, 'بطاقة'),
        'الحفظ 03: ' + format_count(total + 3, 'دقيقة'),
        'الإجراء 04: ' + format_count(total + 4, 'سطر'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_021(entries=None):
    """تقرير حتمي 021 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'رسالة'),
        'الطي 01: ' + format_count(total + 1, 'رسالة'),
        'تم 02: ' + format_count(total + 2, 'رسالة'),
        'التحديث 03: ' + format_count(total + 3, 'رسالة'),
        'التراجع 04: ' + format_count(total + 4, 'سطر'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_022(entries=None):
    """تقرير حتمي 022 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'رسالة'),
        'التأكيد 01: ' + format_count(total + 1, 'سطر'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'ملف'),
        'الإخفاء 03: ' + format_count(total + 3, 'مهمة'),
        'التفاصيل 04: ' + format_count(total + 4, 'أمر'),
        'الحفظ 05: ' + format_count(total + 5, 'دقيقة'),
        'الإخفاء 06: ' + format_count(total + 6, 'سطر'),
        'الطي 07: ' + format_count(total + 7, 'سطر'),
        'تم 08: ' + format_count(total + 8, 'تنبيه'),
        'التحديث 09: ' + format_count(total + 9, 'أمر'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_023(entries=None):
    """تقرير حتمي 023 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'رسالة'),
        'الحفظ 01: ' + format_count(total + 1, 'مهمة'),
        'التصفية 02: ' + format_count(total + 2, 'دقيقة'),
        'المزيد 03: ' + format_count(total + 3, 'ملف'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_024(entries=None):
    """تقرير حتمي 024 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'مهمة'),
        'المزيد 01: ' + format_count(total + 1, 'مهمة'),
        'التوسيع 02: ' + format_count(total + 2, 'مهمة'),
        'أقل 03: ' + format_count(total + 3, 'رسالة'),
        'العرض 04: ' + format_count(total + 4, 'بطاقة'),
        'التفاصيل 05: ' + format_count(total + 5, 'دقيقة'),
        'الفرز 06: ' + format_count(total + 6, 'تنبيه'),
        'العرض 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_025(entries=None):
    """تقرير حتمي 025 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'دقيقة'),
        'أقل 01: ' + format_count(total + 1, 'ملف'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'سطر'),
        'الحالة 03: ' + format_count(total + 3, 'رسالة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_026(entries=None):
    """تقرير حتمي 026 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'رسالة'),
        'الإخفاء 01: ' + format_count(total + 1, 'سطر'),
        'الطي 02: ' + format_count(total + 2, 'ملف'),
        'المسح 03: ' + format_count(total + 3, 'سطر'),
        'فشل 04: ' + format_count(total + 4, 'بطاقة'),
        'البحث 05: ' + format_count(total + 5, 'أمر'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_setup_027(entries=None):
    """تقرير حتمي 027 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'مهمة'),
        'التحديث 01: ' + format_count(total + 1, 'بطاقة'),
        'أقل 02: ' + format_count(total + 2, 'أمر'),
        'البحث 03: ' + format_count(total + 3, 'سطر'),
        'الفرز 04: ' + format_count(total + 4, 'مهمة'),
        'الترتيب 05: ' + format_count(total + 5, 'أمر'),
        'المزيد 06: ' + format_count(total + 6, 'بطاقة'),
        'التراجع 07: ' + format_count(total + 7, 'أمر'),
        'الحالة 08: ' + format_count(total + 8, 'ملف'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'OnboardingSetup00Card', 'OnboardingSetup01Card', 'OnboardingSetup02Card', '_report_setup_001', '_report_setup_002', '_report_setup_003', '_report_setup_004', '_report_setup_005', '_report_setup_006', '_report_setup_007', '_report_setup_008', '_report_setup_009', '_report_setup_010', '_report_setup_011', '_report_setup_012', '_report_setup_013', '_report_setup_014', '_report_setup_015', '_report_setup_016', '_report_setup_017', '_report_setup_018', '_report_setup_019', '_report_setup_020', '_report_setup_021', '_report_setup_022', '_report_setup_023', '_report_setup_024', '_report_setup_025', '_report_setup_026', '_report_setup_027']
