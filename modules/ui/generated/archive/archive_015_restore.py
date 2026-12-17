# -*- coding: utf-8 -*-
"""مكونات واجهة الأرشيف — حزمة restore رقم 15.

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
DEFAULTS = {'المزيد': 21, 'التراجع': 16, 'جارٍ_التنفيذ': 80, 'أقل': 36, 'تم': 16}
LABELS = {'action': 'العرض', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'تنبيه'}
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


class ArchiveRestore00Card(QFrame):
    """بطاقة الأرشيف — restore، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الأرشيف · restore 15 · الحالة'):
        super().__init__(parent)
        self.setObjectName('luna_gen_archive_restore_15_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'restore'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_archive_restore_15_00_header')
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


class ArchiveRestore01Card(QFrame):
    """بطاقة الأرشيف — restore، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الأرشيف · restore 15 · الإخفاء'):
        super().__init__(parent)
        self.setObjectName('luna_gen_archive_restore_15_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'restore'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_archive_restore_15_01_header')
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


class ArchiveRestore02Card(QFrame):
    """بطاقة الأرشيف — restore، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الأرشيف · restore 15 · الحالة'):
        super().__init__(parent)
        self.setObjectName('luna_gen_archive_restore_15_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'restore'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_archive_restore_15_02_header')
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



def _report_restore_001(entries=None):
    """تقرير حتمي 001 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'بطاقة'),
        'تم 01: ' + format_count(total + 1, 'رسالة'),
        'البحث 02: ' + format_count(total + 2, 'مهمة'),
        'الإجراء 03: ' + format_count(total + 3, 'أمر'),
        'تم 04: ' + format_count(total + 4, 'ملف'),
        'الإخفاء 05: ' + format_count(total + 5, 'دقيقة'),
        'الملخص 06: ' + format_count(total + 6, 'بطاقة'),
        'الفرز 07: ' + format_count(total + 7, 'بطاقة'),
        'تم 08: ' + format_count(total + 8, 'سطر'),
        'جارٍ التنفيذ 09: ' + format_count(total + 9, 'بطاقة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_002(entries=None):
    """تقرير حتمي 002 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'رسالة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'بطاقة'),
        'التأكيد 02: ' + format_count(total + 2, 'ملف'),
        'التأكيد 03: ' + format_count(total + 3, 'مهمة'),
        'الحالة 04: ' + format_count(total + 4, 'رسالة'),
        'المسح 05: ' + format_count(total + 5, 'سطر'),
        'فشل 06: ' + format_count(total + 6, 'أمر'),
        'الإجراء 07: ' + format_count(total + 7, 'بطاقة'),
        'الإجراء 08: ' + format_count(total + 8, 'مهمة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_003(entries=None):
    """تقرير حتمي 003 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'أمر'),
        'الإجراء 01: ' + format_count(total + 1, 'سطر'),
        'فشل 02: ' + format_count(total + 2, 'ملف'),
        'الحالة 03: ' + format_count(total + 3, 'مهمة'),
        'الفرز 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_004(entries=None):
    """تقرير حتمي 004 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'سطر'),
        'العرض 01: ' + format_count(total + 1, 'تنبيه'),
        'التوسيع 02: ' + format_count(total + 2, 'رسالة'),
        'الحالة 03: ' + format_count(total + 3, 'مهمة'),
        'الفرز 04: ' + format_count(total + 4, 'تنبيه'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_005(entries=None):
    """تقرير حتمي 005 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'دقيقة'),
        'التوسيع 01: ' + format_count(total + 1, 'سطر'),
        'فشل 02: ' + format_count(total + 2, 'دقيقة'),
        'التفاصيل 03: ' + format_count(total + 3, 'سطر'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_006(entries=None):
    """تقرير حتمي 006 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'ملف'),
        'الفرز 01: ' + format_count(total + 1, 'أمر'),
        'فشل 02: ' + format_count(total + 2, 'بطاقة'),
        'الاسترجاع 03: ' + format_count(total + 3, 'تنبيه'),
        'الحفظ 04: ' + format_count(total + 4, 'دقيقة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_007(entries=None):
    """تقرير حتمي 007 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'ملف'),
        'الاسترجاع 01: ' + format_count(total + 1, 'تنبيه'),
        'الفرز 02: ' + format_count(total + 2, 'تنبيه'),
        'الحالة 03: ' + format_count(total + 3, 'بطاقة'),
        'الطي 04: ' + format_count(total + 4, 'بطاقة'),
        'التحديث 05: ' + format_count(total + 5, 'أمر'),
        'أقل 06: ' + format_count(total + 6, 'مهمة'),
        'الحالة 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_008(entries=None):
    """تقرير حتمي 008 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'مهمة'),
        'الملخص 01: ' + format_count(total + 1, 'أمر'),
        'الإخفاء 02: ' + format_count(total + 2, 'ملف'),
        'الحالة 03: ' + format_count(total + 3, 'أمر'),
        'التأكيد 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_009(entries=None):
    """تقرير حتمي 009 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'سطر'),
        'الحفظ 01: ' + format_count(total + 1, 'مهمة'),
        'المزيد 02: ' + format_count(total + 2, 'أمر'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'ملف'),
        'التفاصيل 04: ' + format_count(total + 4, 'دقيقة'),
        'الحفظ 05: ' + format_count(total + 5, 'بطاقة'),
        'الطي 06: ' + format_count(total + 6, 'رسالة'),
        'البحث 07: ' + format_count(total + 7, 'بطاقة'),
        'التوسيع 08: ' + format_count(total + 8, 'مهمة'),
        'التصفية 09: ' + format_count(total + 9, 'بطاقة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_010(entries=None):
    """تقرير حتمي 010 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'تنبيه'),
        'الطي 01: ' + format_count(total + 1, 'سطر'),
        'الحالة 02: ' + format_count(total + 2, 'ملف'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'دقيقة'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'سطر'),
        'التأكيد 05: ' + format_count(total + 5, 'أمر'),
        'الإجراء 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_011(entries=None):
    """تقرير حتمي 011 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'ملف'),
        'الإجراء 01: ' + format_count(total + 1, 'أمر'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'تنبيه'),
        'الإخفاء 03: ' + format_count(total + 3, 'مهمة'),
        'المسح 04: ' + format_count(total + 4, 'ملف'),
        'البحث 05: ' + format_count(total + 5, 'تنبيه'),
        'التصفية 06: ' + format_count(total + 6, 'بطاقة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_012(entries=None):
    """تقرير حتمي 012 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'أمر'),
        'الطي 01: ' + format_count(total + 1, 'رسالة'),
        'الحالة 02: ' + format_count(total + 2, 'أمر'),
        'الإجراء 03: ' + format_count(total + 3, 'دقيقة'),
        'الحالة 04: ' + format_count(total + 4, 'ملف'),
        'التحديث 05: ' + format_count(total + 5, 'تنبيه'),
        'الفرز 06: ' + format_count(total + 6, 'ملف'),
        'الإخفاء 07: ' + format_count(total + 7, 'ملف'),
        'الاسترجاع 08: ' + format_count(total + 8, 'تنبيه'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_013(entries=None):
    """تقرير حتمي 013 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'رسالة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'رسالة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'رسالة'),
        'التراجع 03: ' + format_count(total + 3, 'رسالة'),
        'فشل 04: ' + format_count(total + 4, 'ملف'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'تنبيه'),
        'البحث 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_014(entries=None):
    """تقرير حتمي 014 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'ملف'),
        'أقل 01: ' + format_count(total + 1, 'أمر'),
        'تم 02: ' + format_count(total + 2, 'دقيقة'),
        'التحديث 03: ' + format_count(total + 3, 'أمر'),
        'التصفية 04: ' + format_count(total + 4, 'ملف'),
        'الترتيب 05: ' + format_count(total + 5, 'مهمة'),
        'أقل 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_015(entries=None):
    """تقرير حتمي 015 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'بطاقة'),
        'التحديث 01: ' + format_count(total + 1, 'تنبيه'),
        'فشل 02: ' + format_count(total + 2, 'أمر'),
        'الحالة 03: ' + format_count(total + 3, 'سطر'),
        'الفرز 04: ' + format_count(total + 4, 'دقيقة'),
        'التراجع 05: ' + format_count(total + 5, 'سطر'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'تنبيه'),
        'التحديث 07: ' + format_count(total + 7, 'تنبيه'),
        'التصفية 08: ' + format_count(total + 8, 'أمر'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_016(entries=None):
    """تقرير حتمي 016 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'تنبيه'),
        'أقل 01: ' + format_count(total + 1, 'تنبيه'),
        'الطي 02: ' + format_count(total + 2, 'تنبيه'),
        'الفرز 03: ' + format_count(total + 3, 'ملف'),
        'التصفية 04: ' + format_count(total + 4, 'دقيقة'),
        'التوسيع 05: ' + format_count(total + 5, 'دقيقة'),
        'الطي 06: ' + format_count(total + 6, 'أمر'),
        'الاسترجاع 07: ' + format_count(total + 7, 'تنبيه'),
        'البحث 08: ' + format_count(total + 8, 'رسالة'),
        'الترتيب 09: ' + format_count(total + 9, 'مهمة'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_017(entries=None):
    """تقرير حتمي 017 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'تنبيه'),
        'البحث 01: ' + format_count(total + 1, 'دقيقة'),
        'المسح 02: ' + format_count(total + 2, 'ملف'),
        'العرض 03: ' + format_count(total + 3, 'مهمة'),
        'الحالة 04: ' + format_count(total + 4, 'بطاقة'),
        'الحفظ 05: ' + format_count(total + 5, 'رسالة'),
        'الاسترجاع 06: ' + format_count(total + 6, 'مهمة'),
        'فشل 07: ' + format_count(total + 7, 'رسالة'),
        'التحديث 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_018(entries=None):
    """تقرير حتمي 018 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'تنبيه'),
        'التوسيع 01: ' + format_count(total + 1, 'أمر'),
        'التأكيد 02: ' + format_count(total + 2, 'رسالة'),
        'الحفظ 03: ' + format_count(total + 3, 'رسالة'),
        'المزيد 04: ' + format_count(total + 4, 'مهمة'),
        'الطي 05: ' + format_count(total + 5, 'ملف'),
        'المسح 06: ' + format_count(total + 6, 'أمر'),
        'المزيد 07: ' + format_count(total + 7, 'سطر'),
        'الملخص 08: ' + format_count(total + 8, 'أمر'),
        'البحث 09: ' + format_count(total + 9, 'تنبيه'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_019(entries=None):
    """تقرير حتمي 019 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'ملف'),
        'الفرز 01: ' + format_count(total + 1, 'دقيقة'),
        'التفاصيل 02: ' + format_count(total + 2, 'أمر'),
        'التأكيد 03: ' + format_count(total + 3, 'رسالة'),
        'الحفظ 04: ' + format_count(total + 4, 'دقيقة'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'بطاقة'),
        'الحفظ 06: ' + format_count(total + 6, 'تنبيه'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_020(entries=None):
    """تقرير حتمي 020 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'تنبيه'),
        'الاسترجاع 01: ' + format_count(total + 1, 'رسالة'),
        'التأكيد 02: ' + format_count(total + 2, 'أمر'),
        'التراجع 03: ' + format_count(total + 3, 'مهمة'),
        'التأكيد 04: ' + format_count(total + 4, 'ملف'),
        'البحث 05: ' + format_count(total + 5, 'مهمة'),
        'التأكيد 06: ' + format_count(total + 6, 'أمر'),
        'التحديث 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_021(entries=None):
    """تقرير حتمي 021 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'أمر'),
        'الإجراء 01: ' + format_count(total + 1, 'دقيقة'),
        'فشل 02: ' + format_count(total + 2, 'سطر'),
        'البحث 03: ' + format_count(total + 3, 'أمر'),
        'الترتيب 04: ' + format_count(total + 4, 'تنبيه'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_022(entries=None):
    """تقرير حتمي 022 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'تنبيه'),
        'المزيد 01: ' + format_count(total + 1, 'دقيقة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'بطاقة'),
        'الترتيب 03: ' + format_count(total + 3, 'دقيقة'),
        'المسح 04: ' + format_count(total + 4, 'سطر'),
        'الحفظ 05: ' + format_count(total + 5, 'بطاقة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_023(entries=None):
    """تقرير حتمي 023 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'أمر'),
        'أقل 01: ' + format_count(total + 1, 'بطاقة'),
        'التحديث 02: ' + format_count(total + 2, 'دقيقة'),
        'التفاصيل 03: ' + format_count(total + 3, 'أمر'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'أمر'),
        'فشل 05: ' + format_count(total + 5, 'مهمة'),
        'أقل 06: ' + format_count(total + 6, 'ملف'),
        'التأكيد 07: ' + format_count(total + 7, 'دقيقة'),
        'المسح 08: ' + format_count(total + 8, 'رسالة'),
        'الاسترجاع 09: ' + format_count(total + 9, 'مهمة'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_024(entries=None):
    """تقرير حتمي 024 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'ملف'),
        'التحديث 01: ' + format_count(total + 1, 'مهمة'),
        'الفرز 02: ' + format_count(total + 2, 'أمر'),
        'الترتيب 03: ' + format_count(total + 3, 'ملف'),
        'الإجراء 04: ' + format_count(total + 4, 'تنبيه'),
        'التحديث 05: ' + format_count(total + 5, 'بطاقة'),
        'التراجع 06: ' + format_count(total + 6, 'بطاقة'),
        'الاسترجاع 07: ' + format_count(total + 7, 'سطر'),
        'جارٍ التنفيذ 08: ' + format_count(total + 8, 'بطاقة'),
        'التأكيد 09: ' + format_count(total + 9, 'ملف'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_025(entries=None):
    """تقرير حتمي 025 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'ملف'),
        'التوسيع 01: ' + format_count(total + 1, 'ملف'),
        'الإجراء 02: ' + format_count(total + 2, 'تنبيه'),
        'التحديث 03: ' + format_count(total + 3, 'سطر'),
        'الترتيب 04: ' + format_count(total + 4, 'ملف'),
        'فشل 05: ' + format_count(total + 5, 'سطر'),
        'المزيد 06: ' + format_count(total + 6, 'بطاقة'),
        'التوسيع 07: ' + format_count(total + 7, 'بطاقة'),
        'أقل 08: ' + format_count(total + 8, 'مهمة'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_026(entries=None):
    """تقرير حتمي 026 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'تنبيه'),
        'المزيد 01: ' + format_count(total + 1, 'رسالة'),
        'العرض 02: ' + format_count(total + 2, 'رسالة'),
        'تم 03: ' + format_count(total + 3, 'أمر'),
        'العرض 04: ' + format_count(total + 4, 'دقيقة'),
        'أقل 05: ' + format_count(total + 5, 'دقيقة'),
        'فشل 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_restore_027(entries=None):
    """تقرير حتمي 027 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'أمر'),
        'فشل 01: ' + format_count(total + 1, 'أمر'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'أمر'),
        'الملخص 03: ' + format_count(total + 3, 'ملف'),
        'الحالة 04: ' + format_count(total + 4, 'ملف'),
        'الطي 05: ' + format_count(total + 5, 'بطاقة'),
        'المسح 06: ' + format_count(total + 6, 'تنبيه'),
        'التفاصيل 07: ' + format_count(total + 7, 'أمر'),
        'الاسترجاع 08: ' + format_count(total + 8, 'دقيقة'),
        'البحث 09: ' + format_count(total + 9, 'رسالة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'ArchiveRestore00Card', 'ArchiveRestore01Card', 'ArchiveRestore02Card', '_report_restore_001', '_report_restore_002', '_report_restore_003', '_report_restore_004', '_report_restore_005', '_report_restore_006', '_report_restore_007', '_report_restore_008', '_report_restore_009', '_report_restore_010', '_report_restore_011', '_report_restore_012', '_report_restore_013', '_report_restore_014', '_report_restore_015', '_report_restore_016', '_report_restore_017', '_report_restore_018', '_report_restore_019', '_report_restore_020', '_report_restore_021', '_report_restore_022', '_report_restore_023', '_report_restore_024', '_report_restore_025', '_report_restore_026', '_report_restore_027']
