# -*- coding: utf-8 -*-
"""مكونات واجهة التأهيل الأول — حزمة checklist رقم 10.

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
DEFAULTS = {'الملخص': 62, 'التصفية': 57, 'الفرز': 19, 'الاسترجاع': 11, 'التفاصيل': 29, 'المسح': 59, 'التوسيع': 13}
LABELS = {'action': 'فشل', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'رسالة'}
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


class OnboardingChecklist00Card(QFrame):
    """بطاقة التأهيل الأول — checklist، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التأهيل الأول · checklist 10 · الترتيب'):
        super().__init__(parent)
        self.setObjectName('luna_gen_onboarding_checklist_10_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'checklist'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_onboarding_checklist_10_00_header')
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


class OnboardingChecklist01Card(QFrame):
    """بطاقة التأهيل الأول — checklist، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التأهيل الأول · checklist 10 · المزيد'):
        super().__init__(parent)
        self.setObjectName('luna_gen_onboarding_checklist_10_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'checklist'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_onboarding_checklist_10_01_header')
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


class OnboardingChecklist02Card(QFrame):
    """بطاقة التأهيل الأول — checklist، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التأهيل الأول · checklist 10 · فشل'):
        super().__init__(parent)
        self.setObjectName('luna_gen_onboarding_checklist_10_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'checklist'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_onboarding_checklist_10_02_header')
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



def _report_checklist_001(entries=None):
    """تقرير حتمي 001 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'أمر'),
        'التحديث 01: ' + format_count(total + 1, 'تنبيه'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'تنبيه'),
        'الإجراء 03: ' + format_count(total + 3, 'رسالة'),
        'الترتيب 04: ' + format_count(total + 4, 'تنبيه'),
        'فشل 05: ' + format_count(total + 5, 'مهمة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_002(entries=None):
    """تقرير حتمي 002 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'رسالة'),
        'الحفظ 01: ' + format_count(total + 1, 'سطر'),
        'الحالة 02: ' + format_count(total + 2, 'مهمة'),
        'العرض 03: ' + format_count(total + 3, 'بطاقة'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'أمر'),
        'التراجع 05: ' + format_count(total + 5, 'رسالة'),
        'الإخفاء 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_003(entries=None):
    """تقرير حتمي 003 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'بطاقة'),
        'الحفظ 01: ' + format_count(total + 1, 'سطر'),
        'الإجراء 02: ' + format_count(total + 2, 'ملف'),
        'التراجع 03: ' + format_count(total + 3, 'دقيقة'),
        'التراجع 04: ' + format_count(total + 4, 'سطر'),
        'تم 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_004(entries=None):
    """تقرير حتمي 004 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'أمر'),
        'التراجع 01: ' + format_count(total + 1, 'أمر'),
        'التأكيد 02: ' + format_count(total + 2, 'مهمة'),
        'أقل 03: ' + format_count(total + 3, 'تنبيه'),
        'الملخص 04: ' + format_count(total + 4, 'ملف'),
        'التحديث 05: ' + format_count(total + 5, 'بطاقة'),
        'المزيد 06: ' + format_count(total + 6, 'أمر'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'أمر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_005(entries=None):
    """تقرير حتمي 005 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'ملف'),
        'المزيد 01: ' + format_count(total + 1, 'رسالة'),
        'التوسيع 02: ' + format_count(total + 2, 'سطر'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'بطاقة'),
        'الحالة 04: ' + format_count(total + 4, 'رسالة'),
        'البحث 05: ' + format_count(total + 5, 'ملف'),
        'الاسترجاع 06: ' + format_count(total + 6, 'تنبيه'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'سطر'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_006(entries=None):
    """تقرير حتمي 006 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'ملف'),
        'الفرز 01: ' + format_count(total + 1, 'مهمة'),
        'الفرز 02: ' + format_count(total + 2, 'رسالة'),
        'الإخفاء 03: ' + format_count(total + 3, 'دقيقة'),
        'تم 04: ' + format_count(total + 4, 'دقيقة'),
        'التحديث 05: ' + format_count(total + 5, 'مهمة'),
        'التأكيد 06: ' + format_count(total + 6, 'تنبيه'),
        'الترتيب 07: ' + format_count(total + 7, 'بطاقة'),
        'العرض 08: ' + format_count(total + 8, 'تنبيه'),
        'المسح 09: ' + format_count(total + 9, 'رسالة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_007(entries=None):
    """تقرير حتمي 007 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'مهمة'),
        'تم 01: ' + format_count(total + 1, 'بطاقة'),
        'الفرز 02: ' + format_count(total + 2, 'أمر'),
        'الاسترجاع 03: ' + format_count(total + 3, 'مهمة'),
        'الإجراء 04: ' + format_count(total + 4, 'دقيقة'),
        'الإخفاء 05: ' + format_count(total + 5, 'دقيقة'),
        'الاسترجاع 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_008(entries=None):
    """تقرير حتمي 008 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'أمر'),
        'البحث 01: ' + format_count(total + 1, 'مهمة'),
        'الملخص 02: ' + format_count(total + 2, 'تنبيه'),
        'التفاصيل 03: ' + format_count(total + 3, 'بطاقة'),
        'التحديث 04: ' + format_count(total + 4, 'تنبيه'),
        'التحديث 05: ' + format_count(total + 5, 'دقيقة'),
        'الملخص 06: ' + format_count(total + 6, 'سطر'),
        'الاسترجاع 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_009(entries=None):
    """تقرير حتمي 009 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'سطر'),
        'الفرز 01: ' + format_count(total + 1, 'بطاقة'),
        'الملخص 02: ' + format_count(total + 2, 'تنبيه'),
        'التأكيد 03: ' + format_count(total + 3, 'ملف'),
        'أقل 04: ' + format_count(total + 4, 'دقيقة'),
        'التصفية 05: ' + format_count(total + 5, 'ملف'),
        'العرض 06: ' + format_count(total + 6, 'سطر'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'دقيقة'),
        'الطي 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_010(entries=None):
    """تقرير حتمي 010 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'ملف'),
        'الحالة 01: ' + format_count(total + 1, 'ملف'),
        'التراجع 02: ' + format_count(total + 2, 'رسالة'),
        'العرض 03: ' + format_count(total + 3, 'مهمة'),
        'التراجع 04: ' + format_count(total + 4, 'دقيقة'),
        'أقل 05: ' + format_count(total + 5, 'تنبيه'),
        'البحث 06: ' + format_count(total + 6, 'تنبيه'),
        'المسح 07: ' + format_count(total + 7, 'بطاقة'),
        'الحالة 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_011(entries=None):
    """تقرير حتمي 011 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'دقيقة'),
        'الحفظ 01: ' + format_count(total + 1, 'مهمة'),
        'البحث 02: ' + format_count(total + 2, 'رسالة'),
        'التصفية 03: ' + format_count(total + 3, 'أمر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_012(entries=None):
    """تقرير حتمي 012 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'رسالة'),
        'فشل 01: ' + format_count(total + 1, 'سطر'),
        'الحفظ 02: ' + format_count(total + 2, 'دقيقة'),
        'المسح 03: ' + format_count(total + 3, 'سطر'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'رسالة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_013(entries=None):
    """تقرير حتمي 013 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'دقيقة'),
        'التصفية 01: ' + format_count(total + 1, 'رسالة'),
        'العرض 02: ' + format_count(total + 2, 'بطاقة'),
        'البحث 03: ' + format_count(total + 3, 'رسالة'),
        'الإجراء 04: ' + format_count(total + 4, 'تنبيه'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_014(entries=None):
    """تقرير حتمي 014 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'دقيقة'),
        'المسح 01: ' + format_count(total + 1, 'ملف'),
        'أقل 02: ' + format_count(total + 2, 'أمر'),
        'البحث 03: ' + format_count(total + 3, 'تنبيه'),
        'الطي 04: ' + format_count(total + 4, 'رسالة'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'تنبيه'),
        'الطي 06: ' + format_count(total + 6, 'سطر'),
        'البحث 07: ' + format_count(total + 7, 'رسالة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_015(entries=None):
    """تقرير حتمي 015 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'أمر'),
        'التوسيع 01: ' + format_count(total + 1, 'سطر'),
        'العرض 02: ' + format_count(total + 2, 'تنبيه'),
        'الترتيب 03: ' + format_count(total + 3, 'أمر'),
        'التوسيع 04: ' + format_count(total + 4, 'رسالة'),
        'التوسيع 05: ' + format_count(total + 5, 'رسالة'),
        'الإجراء 06: ' + format_count(total + 6, 'أمر'),
        'فشل 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_016(entries=None):
    """تقرير حتمي 016 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'مهمة'),
        'الطي 01: ' + format_count(total + 1, 'ملف'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'تنبيه'),
        'الفرز 03: ' + format_count(total + 3, 'ملف'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_017(entries=None):
    """تقرير حتمي 017 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'بطاقة'),
        'الإخفاء 01: ' + format_count(total + 1, 'سطر'),
        'الإخفاء 02: ' + format_count(total + 2, 'أمر'),
        'التحديث 03: ' + format_count(total + 3, 'سطر'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'ملف'),
        'التأكيد 05: ' + format_count(total + 5, 'رسالة'),
        'التفاصيل 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_018(entries=None):
    """تقرير حتمي 018 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'بطاقة'),
        'التفاصيل 01: ' + format_count(total + 1, 'رسالة'),
        'التوسيع 02: ' + format_count(total + 2, 'ملف'),
        'التراجع 03: ' + format_count(total + 3, 'سطر'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'مهمة'),
        'العرض 05: ' + format_count(total + 5, 'رسالة'),
        'الفرز 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_019(entries=None):
    """تقرير حتمي 019 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'سطر'),
        'الملخص 01: ' + format_count(total + 1, 'رسالة'),
        'التأكيد 02: ' + format_count(total + 2, 'بطاقة'),
        'التفاصيل 03: ' + format_count(total + 3, 'رسالة'),
        'الترتيب 04: ' + format_count(total + 4, 'رسالة'),
        'التأكيد 05: ' + format_count(total + 5, 'سطر'),
        'العرض 06: ' + format_count(total + 6, 'دقيقة'),
        'الإخفاء 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_020(entries=None):
    """تقرير حتمي 020 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'دقيقة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'ملف'),
        'الإجراء 02: ' + format_count(total + 2, 'مهمة'),
        'الاسترجاع 03: ' + format_count(total + 3, 'بطاقة'),
        'التصفية 04: ' + format_count(total + 4, 'رسالة'),
        'التفاصيل 05: ' + format_count(total + 5, 'أمر'),
        'تم 06: ' + format_count(total + 6, 'بطاقة'),
        'التحديث 07: ' + format_count(total + 7, 'تنبيه'),
        'الإجراء 08: ' + format_count(total + 8, 'بطاقة'),
        'العرض 09: ' + format_count(total + 9, 'دقيقة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_021(entries=None):
    """تقرير حتمي 021 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'ملف'),
        'الإخفاء 01: ' + format_count(total + 1, 'بطاقة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'رسالة'),
        'التأكيد 03: ' + format_count(total + 3, 'أمر'),
        'الطي 04: ' + format_count(total + 4, 'سطر'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'دقيقة'),
        'الإخفاء 06: ' + format_count(total + 6, 'بطاقة'),
        'الاسترجاع 07: ' + format_count(total + 7, 'سطر'),
        'التراجع 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_022(entries=None):
    """تقرير حتمي 022 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'مهمة'),
        'الترتيب 01: ' + format_count(total + 1, 'رسالة'),
        'الحالة 02: ' + format_count(total + 2, 'رسالة'),
        'التحديث 03: ' + format_count(total + 3, 'تنبيه'),
        'المزيد 04: ' + format_count(total + 4, 'رسالة'),
        'فشل 05: ' + format_count(total + 5, 'ملف'),
        'التحديث 06: ' + format_count(total + 6, 'رسالة'),
        'التوسيع 07: ' + format_count(total + 7, 'رسالة'),
        'الحفظ 08: ' + format_count(total + 8, 'سطر'),
        'أقل 09: ' + format_count(total + 9, 'بطاقة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_023(entries=None):
    """تقرير حتمي 023 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'سطر'),
        'الحفظ 01: ' + format_count(total + 1, 'ملف'),
        'المسح 02: ' + format_count(total + 2, 'دقيقة'),
        'الطي 03: ' + format_count(total + 3, 'تنبيه'),
        'التراجع 04: ' + format_count(total + 4, 'تنبيه'),
        'الإخفاء 05: ' + format_count(total + 5, 'مهمة'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_024(entries=None):
    """تقرير حتمي 024 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'مهمة'),
        'الاسترجاع 01: ' + format_count(total + 1, 'تنبيه'),
        'فشل 02: ' + format_count(total + 2, 'رسالة'),
        'المزيد 03: ' + format_count(total + 3, 'سطر'),
        'العرض 04: ' + format_count(total + 4, 'أمر'),
        'الإجراء 05: ' + format_count(total + 5, 'بطاقة'),
        'العرض 06: ' + format_count(total + 6, 'مهمة'),
        'الحفظ 07: ' + format_count(total + 7, 'سطر'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_025(entries=None):
    """تقرير حتمي 025 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'مهمة'),
        'الترتيب 01: ' + format_count(total + 1, 'دقيقة'),
        'تم 02: ' + format_count(total + 2, 'أمر'),
        'التصفية 03: ' + format_count(total + 3, 'سطر'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_026(entries=None):
    """تقرير حتمي 026 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'مهمة'),
        'التأكيد 01: ' + format_count(total + 1, 'بطاقة'),
        'الإجراء 02: ' + format_count(total + 2, 'دقيقة'),
        'الملخص 03: ' + format_count(total + 3, 'بطاقة'),
        'الترتيب 04: ' + format_count(total + 4, 'مهمة'),
        'التفاصيل 05: ' + format_count(total + 5, 'سطر'),
        'التحديث 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_checklist_027(entries=None):
    """تقرير حتمي 027 لمساحة التأهيل الأول — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'بطاقة'),
        'الإخفاء 01: ' + format_count(total + 1, 'أمر'),
        'التحديث 02: ' + format_count(total + 2, 'دقيقة'),
        'الفرز 03: ' + format_count(total + 3, 'ملف'),
        'المسح 04: ' + format_count(total + 4, 'سطر'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'OnboardingChecklist00Card', 'OnboardingChecklist01Card', 'OnboardingChecklist02Card', '_report_checklist_001', '_report_checklist_002', '_report_checklist_003', '_report_checklist_004', '_report_checklist_005', '_report_checklist_006', '_report_checklist_007', '_report_checklist_008', '_report_checklist_009', '_report_checklist_010', '_report_checklist_011', '_report_checklist_012', '_report_checklist_013', '_report_checklist_014', '_report_checklist_015', '_report_checklist_016', '_report_checklist_017', '_report_checklist_018', '_report_checklist_019', '_report_checklist_020', '_report_checklist_021', '_report_checklist_022', '_report_checklist_023', '_report_checklist_024', '_report_checklist_025', '_report_checklist_026', '_report_checklist_027']
