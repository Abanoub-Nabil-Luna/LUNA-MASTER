# -*- coding: utf-8 -*-
"""مكونات واجهة التعريب — حزمة glossary رقم 18.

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
DEFAULTS = {'المزيد': 78, 'التفاصيل': 50, 'العرض': 93, 'الترتيب': 89, 'فشل': 83}
LABELS = {'action': 'البحث', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'دقيقة'}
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


class I18nGlossary00Card(QFrame):
    """بطاقة التعريب — glossary، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التعريب · glossary 18 · جارٍ التنفيذ'):
        super().__init__(parent)
        self.setObjectName('luna_gen_i18n_glossary_18_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'glossary'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_i18n_glossary_18_00_header')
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


class I18nGlossary01Card(QFrame):
    """بطاقة التعريب — glossary، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التعريب · glossary 18 · جارٍ التنفيذ'):
        super().__init__(parent)
        self.setObjectName('luna_gen_i18n_glossary_18_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'glossary'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_i18n_glossary_18_01_header')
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


class I18nGlossary02Card(QFrame):
    """بطاقة التعريب — glossary، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='التعريب · glossary 18 · التفاصيل'):
        super().__init__(parent)
        self.setObjectName('luna_gen_i18n_glossary_18_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'glossary'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_i18n_glossary_18_02_header')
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



def _report_glossary_001(entries=None):
    """تقرير حتمي 001 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'مهمة'),
        'الحالة 01: ' + format_count(total + 1, 'دقيقة'),
        'الملخص 02: ' + format_count(total + 2, 'سطر'),
        'التحديث 03: ' + format_count(total + 3, 'تنبيه'),
        'الحالة 04: ' + format_count(total + 4, 'سطر'),
        'الفرز 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_002(entries=None):
    """تقرير حتمي 002 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'تنبيه'),
        'التأكيد 01: ' + format_count(total + 1, 'أمر'),
        'الفرز 02: ' + format_count(total + 2, 'مهمة'),
        'فشل 03: ' + format_count(total + 3, 'ملف'),
        'التصفية 04: ' + format_count(total + 4, 'تنبيه'),
        'التوسيع 05: ' + format_count(total + 5, 'بطاقة'),
        'التحديث 06: ' + format_count(total + 6, 'أمر'),
        'البحث 07: ' + format_count(total + 7, 'رسالة'),
        'التأكيد 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_003(entries=None):
    """تقرير حتمي 003 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'رسالة'),
        'العرض 01: ' + format_count(total + 1, 'مهمة'),
        'التراجع 02: ' + format_count(total + 2, 'تنبيه'),
        'الفرز 03: ' + format_count(total + 3, 'سطر'),
        'الحفظ 04: ' + format_count(total + 4, 'دقيقة'),
        'الترتيب 05: ' + format_count(total + 5, 'سطر'),
        'المزيد 06: ' + format_count(total + 6, 'أمر'),
        'التأكيد 07: ' + format_count(total + 7, 'مهمة'),
        'الطي 08: ' + format_count(total + 8, 'دقيقة'),
        'الملخص 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_004(entries=None):
    """تقرير حتمي 004 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'أمر'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'مهمة'),
        'الفرز 02: ' + format_count(total + 2, 'دقيقة'),
        'التوسيع 03: ' + format_count(total + 3, 'أمر'),
        'الطي 04: ' + format_count(total + 4, 'تنبيه'),
        'المزيد 05: ' + format_count(total + 5, 'أمر'),
        'التراجع 06: ' + format_count(total + 6, 'تنبيه'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_005(entries=None):
    """تقرير حتمي 005 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'بطاقة'),
        'الطي 01: ' + format_count(total + 1, 'دقيقة'),
        'البحث 02: ' + format_count(total + 2, 'رسالة'),
        'البحث 03: ' + format_count(total + 3, 'رسالة'),
        'تم 04: ' + format_count(total + 4, 'ملف'),
        'التوسيع 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_006(entries=None):
    """تقرير حتمي 006 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'أمر'),
        'المسح 01: ' + format_count(total + 1, 'بطاقة'),
        'أقل 02: ' + format_count(total + 2, 'بطاقة'),
        'الإخفاء 03: ' + format_count(total + 3, 'دقيقة'),
        'تم 04: ' + format_count(total + 4, 'دقيقة'),
        'التراجع 05: ' + format_count(total + 5, 'بطاقة'),
        'العرض 06: ' + format_count(total + 6, 'دقيقة'),
        'البحث 07: ' + format_count(total + 7, 'أمر'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_007(entries=None):
    """تقرير حتمي 007 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'دقيقة'),
        'التصفية 01: ' + format_count(total + 1, 'سطر'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'مهمة'),
        'الحالة 03: ' + format_count(total + 3, 'تنبيه'),
        'التفاصيل 04: ' + format_count(total + 4, 'سطر'),
        'الملخص 05: ' + format_count(total + 5, 'ملف'),
        'أقل 06: ' + format_count(total + 6, 'أمر'),
        'التوسيع 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_008(entries=None):
    """تقرير حتمي 008 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'سطر'),
        'البحث 01: ' + format_count(total + 1, 'أمر'),
        'الفرز 02: ' + format_count(total + 2, 'رسالة'),
        'فشل 03: ' + format_count(total + 3, 'سطر'),
        'المزيد 04: ' + format_count(total + 4, 'مهمة'),
        'الحفظ 05: ' + format_count(total + 5, 'دقيقة'),
        'فشل 06: ' + format_count(total + 6, 'دقيقة'),
        'التوسيع 07: ' + format_count(total + 7, 'ملف'),
        'التأكيد 08: ' + format_count(total + 8, 'مهمة'),
        'الاسترجاع 09: ' + format_count(total + 9, 'رسالة'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_009(entries=None):
    """تقرير حتمي 009 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'دقيقة'),
        'الإخفاء 01: ' + format_count(total + 1, 'تنبيه'),
        'الحفظ 02: ' + format_count(total + 2, 'دقيقة'),
        'البحث 03: ' + format_count(total + 3, 'مهمة'),
        'الفرز 04: ' + format_count(total + 4, 'بطاقة'),
        'الترتيب 05: ' + format_count(total + 5, 'رسالة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_010(entries=None):
    """تقرير حتمي 010 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'أمر'),
        'الاسترجاع 01: ' + format_count(total + 1, 'دقيقة'),
        'التصفية 02: ' + format_count(total + 2, 'مهمة'),
        'التراجع 03: ' + format_count(total + 3, 'مهمة'),
        'التصفية 04: ' + format_count(total + 4, 'أمر'),
        'تم 05: ' + format_count(total + 5, 'دقيقة'),
        'الترتيب 06: ' + format_count(total + 6, 'رسالة'),
        'التصفية 07: ' + format_count(total + 7, 'مهمة'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_011(entries=None):
    """تقرير حتمي 011 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'بطاقة'),
        'أقل 01: ' + format_count(total + 1, 'أمر'),
        'الترتيب 02: ' + format_count(total + 2, 'سطر'),
        'التحديث 03: ' + format_count(total + 3, 'سطر'),
        'التصفية 04: ' + format_count(total + 4, 'دقيقة'),
        'التراجع 05: ' + format_count(total + 5, 'رسالة'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'مهمة'),
        'الحفظ 07: ' + format_count(total + 7, 'دقيقة'),
        'الإجراء 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_012(entries=None):
    """تقرير حتمي 012 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'رسالة'),
        'المزيد 01: ' + format_count(total + 1, 'رسالة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'دقيقة'),
        'الطي 03: ' + format_count(total + 3, 'رسالة'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_013(entries=None):
    """تقرير حتمي 013 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'أمر'),
        'الحفظ 01: ' + format_count(total + 1, 'سطر'),
        'التفاصيل 02: ' + format_count(total + 2, 'مهمة'),
        'الحفظ 03: ' + format_count(total + 3, 'سطر'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_014(entries=None):
    """تقرير حتمي 014 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'بطاقة'),
        'التأكيد 01: ' + format_count(total + 1, 'أمر'),
        'التوسيع 02: ' + format_count(total + 2, 'مهمة'),
        'تم 03: ' + format_count(total + 3, 'أمر'),
        'الحالة 04: ' + format_count(total + 4, 'ملف'),
        'أقل 05: ' + format_count(total + 5, 'رسالة'),
        'أقل 06: ' + format_count(total + 6, 'أمر'),
        'التراجع 07: ' + format_count(total + 7, 'دقيقة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_015(entries=None):
    """تقرير حتمي 015 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'رسالة'),
        'التفاصيل 01: ' + format_count(total + 1, 'رسالة'),
        'الملخص 02: ' + format_count(total + 2, 'سطر'),
        'العرض 03: ' + format_count(total + 3, 'دقيقة'),
        'التوسيع 04: ' + format_count(total + 4, 'رسالة'),
        'الحفظ 05: ' + format_count(total + 5, 'رسالة'),
        'البحث 06: ' + format_count(total + 6, 'بطاقة'),
        'المسح 07: ' + format_count(total + 7, 'دقيقة'),
        'العرض 08: ' + format_count(total + 8, 'تنبيه'),
        'التوسيع 09: ' + format_count(total + 9, 'أمر'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_016(entries=None):
    """تقرير حتمي 016 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'دقيقة'),
        'الاسترجاع 01: ' + format_count(total + 1, 'سطر'),
        'المسح 02: ' + format_count(total + 2, 'مهمة'),
        'الاسترجاع 03: ' + format_count(total + 3, 'ملف'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_017(entries=None):
    """تقرير حتمي 017 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'تنبيه'),
        'تم 01: ' + format_count(total + 1, 'تنبيه'),
        'الطي 02: ' + format_count(total + 2, 'سطر'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'سطر'),
        'المسح 04: ' + format_count(total + 4, 'تنبيه'),
        'الحفظ 05: ' + format_count(total + 5, 'دقيقة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_018(entries=None):
    """تقرير حتمي 018 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'مهمة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'رسالة'),
        'الملخص 02: ' + format_count(total + 2, 'بطاقة'),
        'التصفية 03: ' + format_count(total + 3, 'بطاقة'),
        'المسح 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_019(entries=None):
    """تقرير حتمي 019 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'سطر'),
        'المزيد 01: ' + format_count(total + 1, 'رسالة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'دقيقة'),
        'التأكيد 03: ' + format_count(total + 3, 'أمر'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_020(entries=None):
    """تقرير حتمي 020 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'تنبيه'),
        'المسح 01: ' + format_count(total + 1, 'سطر'),
        'فشل 02: ' + format_count(total + 2, 'سطر'),
        'الطي 03: ' + format_count(total + 3, 'مهمة'),
        'التراجع 04: ' + format_count(total + 4, 'رسالة'),
        'التحديث 05: ' + format_count(total + 5, 'أمر'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_021(entries=None):
    """تقرير حتمي 021 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'أمر'),
        'المسح 01: ' + format_count(total + 1, 'أمر'),
        'التوسيع 02: ' + format_count(total + 2, 'دقيقة'),
        'أقل 03: ' + format_count(total + 3, 'دقيقة'),
        'التأكيد 04: ' + format_count(total + 4, 'أمر'),
        'الإخفاء 05: ' + format_count(total + 5, 'دقيقة'),
        'الفرز 06: ' + format_count(total + 6, 'مهمة'),
        'الإجراء 07: ' + format_count(total + 7, 'رسالة'),
        'الترتيب 08: ' + format_count(total + 8, 'رسالة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_022(entries=None):
    """تقرير حتمي 022 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'تنبيه'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'تنبيه'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'دقيقة'),
        'الحفظ 03: ' + format_count(total + 3, 'أمر'),
        'الفرز 04: ' + format_count(total + 4, 'رسالة'),
        'المزيد 05: ' + format_count(total + 5, 'دقيقة'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'بطاقة'),
        'الاسترجاع 07: ' + format_count(total + 7, 'مهمة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_023(entries=None):
    """تقرير حتمي 023 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'أمر'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'مهمة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'سطر'),
        'الاسترجاع 03: ' + format_count(total + 3, 'تنبيه'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_024(entries=None):
    """تقرير حتمي 024 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'مهمة'),
        'المزيد 01: ' + format_count(total + 1, 'ملف'),
        'الإجراء 02: ' + format_count(total + 2, 'بطاقة'),
        'الاسترجاع 03: ' + format_count(total + 3, 'مهمة'),
        'التراجع 04: ' + format_count(total + 4, 'مهمة'),
        'المسح 05: ' + format_count(total + 5, 'رسالة'),
        'الحالة 06: ' + format_count(total + 6, 'دقيقة'),
        'التراجع 07: ' + format_count(total + 7, 'سطر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_025(entries=None):
    """تقرير حتمي 025 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'مهمة'),
        'الملخص 01: ' + format_count(total + 1, 'رسالة'),
        'الطي 02: ' + format_count(total + 2, 'سطر'),
        'فشل 03: ' + format_count(total + 3, 'سطر'),
        'الترتيب 04: ' + format_count(total + 4, 'تنبيه'),
        'الترتيب 05: ' + format_count(total + 5, 'دقيقة'),
        'البحث 06: ' + format_count(total + 6, 'مهمة'),
        'الحفظ 07: ' + format_count(total + 7, 'ملف'),
        'الإخفاء 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_026(entries=None):
    """تقرير حتمي 026 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'تنبيه'),
        'الإخفاء 01: ' + format_count(total + 1, 'رسالة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'سطر'),
        'التراجع 03: ' + format_count(total + 3, 'تنبيه'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_027(entries=None):
    """تقرير حتمي 027 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'دقيقة'),
        'الحالة 01: ' + format_count(total + 1, 'بطاقة'),
        'التراجع 02: ' + format_count(total + 2, 'ملف'),
        'الحالة 03: ' + format_count(total + 3, 'تنبيه'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'ملف'),
        'البحث 05: ' + format_count(total + 5, 'أمر'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_glossary_028(entries=None):
    """تقرير حتمي 028 لمساحة التعريب — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'أمر'),
        'الترتيب 01: ' + format_count(total + 1, 'تنبيه'),
        'الإجراء 02: ' + format_count(total + 2, 'دقيقة'),
        'الترتيب 03: ' + format_count(total + 3, 'ملف'),
        'العرض 04: ' + format_count(total + 4, 'تنبيه'),
        'المسح 05: ' + format_count(total + 5, 'أمر'),
        'الاسترجاع 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'I18nGlossary00Card', 'I18nGlossary01Card', 'I18nGlossary02Card', '_report_glossary_001', '_report_glossary_002', '_report_glossary_003', '_report_glossary_004', '_report_glossary_005', '_report_glossary_006', '_report_glossary_007', '_report_glossary_008', '_report_glossary_009', '_report_glossary_010', '_report_glossary_011', '_report_glossary_012', '_report_glossary_013', '_report_glossary_014', '_report_glossary_015', '_report_glossary_016', '_report_glossary_017', '_report_glossary_018', '_report_glossary_019', '_report_glossary_020', '_report_glossary_021', '_report_glossary_022', '_report_glossary_023', '_report_glossary_024', '_report_glossary_025', '_report_glossary_026', '_report_glossary_027', '_report_glossary_028']
