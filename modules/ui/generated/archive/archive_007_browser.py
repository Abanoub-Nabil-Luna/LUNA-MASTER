# -*- coding: utf-8 -*-
"""مكونات واجهة الأرشيف — حزمة browser رقم 07.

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
DEFAULTS = {'تم': 66, 'فشل': 99, 'الملخص': 70, 'التراجع': 63, 'العرض': 60}
LABELS = {'action': 'التصفية', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'تنبيه'}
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


class ArchiveBrowser00Card(QFrame):
    """بطاقة الأرشيف — browser، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الأرشيف · browser 07 · الإخفاء'):
        super().__init__(parent)
        self.setObjectName('luna_gen_archive_browser_07_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'browser'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_archive_browser_07_00_header')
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


class ArchiveBrowser01Card(QFrame):
    """بطاقة الأرشيف — browser، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الأرشيف · browser 07 · جارٍ التنفيذ'):
        super().__init__(parent)
        self.setObjectName('luna_gen_archive_browser_07_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'browser'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_archive_browser_07_01_header')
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


class ArchiveBrowser02Card(QFrame):
    """بطاقة الأرشيف — browser، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الأرشيف · browser 07 · الحفظ'):
        super().__init__(parent)
        self.setObjectName('luna_gen_archive_browser_07_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'browser'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_archive_browser_07_02_header')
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



def _report_browser_001(entries=None):
    """تقرير حتمي 001 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'سطر'),
        'الحالة 01: ' + format_count(total + 1, 'ملف'),
        'التفاصيل 02: ' + format_count(total + 2, 'تنبيه'),
        'الحالة 03: ' + format_count(total + 3, 'أمر'),
        'المسح 04: ' + format_count(total + 4, 'دقيقة'),
        'الملخص 05: ' + format_count(total + 5, 'بطاقة'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_002(entries=None):
    """تقرير حتمي 002 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الاسترجاع 00: ' + format_count(total + 0, 'دقيقة'),
        'المزيد 01: ' + format_count(total + 1, 'سطر'),
        'التراجع 02: ' + format_count(total + 2, 'سطر'),
        'الملخص 03: ' + format_count(total + 3, 'ملف'),
        'الإخفاء 04: ' + format_count(total + 4, 'تنبيه'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_003(entries=None):
    """تقرير حتمي 003 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'تنبيه'),
        'التفاصيل 01: ' + format_count(total + 1, 'أمر'),
        'الإخفاء 02: ' + format_count(total + 2, 'ملف'),
        'التحديث 03: ' + format_count(total + 3, 'رسالة'),
        'العرض 04: ' + format_count(total + 4, 'ملف'),
        'فشل 05: ' + format_count(total + 5, 'سطر'),
        'الحفظ 06: ' + format_count(total + 6, 'تنبيه'),
        'المزيد 07: ' + format_count(total + 7, 'تنبيه'),
        'التحديث 08: ' + format_count(total + 8, 'بطاقة'),
        'أقل 09: ' + format_count(total + 9, 'بطاقة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_004(entries=None):
    """تقرير حتمي 004 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'ملف'),
        'الفرز 01: ' + format_count(total + 1, 'ملف'),
        'الملخص 02: ' + format_count(total + 2, 'دقيقة'),
        'التصفية 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_005(entries=None):
    """تقرير حتمي 005 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'ملف'),
        'الترتيب 01: ' + format_count(total + 1, 'دقيقة'),
        'التأكيد 02: ' + format_count(total + 2, 'تنبيه'),
        'التفاصيل 03: ' + format_count(total + 3, 'دقيقة'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'ملف'),
        'المزيد 05: ' + format_count(total + 5, 'ملف'),
        'التأكيد 06: ' + format_count(total + 6, 'رسالة'),
        'الترتيب 07: ' + format_count(total + 7, 'مهمة'),
        'المزيد 08: ' + format_count(total + 8, 'أمر'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_006(entries=None):
    """تقرير حتمي 006 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'سطر'),
        'الترتيب 01: ' + format_count(total + 1, 'أمر'),
        'أقل 02: ' + format_count(total + 2, 'دقيقة'),
        'المسح 03: ' + format_count(total + 3, 'بطاقة'),
        'فشل 04: ' + format_count(total + 4, 'بطاقة'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_007(entries=None):
    """تقرير حتمي 007 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'مهمة'),
        'التفاصيل 01: ' + format_count(total + 1, 'مهمة'),
        'الملخص 02: ' + format_count(total + 2, 'مهمة'),
        'الفرز 03: ' + format_count(total + 3, 'مهمة'),
        'الحفظ 04: ' + format_count(total + 4, 'تنبيه'),
        'المزيد 05: ' + format_count(total + 5, 'تنبيه'),
        'التوسيع 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_008(entries=None):
    """تقرير حتمي 008 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'مهمة'),
        'الطي 01: ' + format_count(total + 1, 'دقيقة'),
        'الإجراء 02: ' + format_count(total + 2, 'تنبيه'),
        'الإجراء 03: ' + format_count(total + 3, 'تنبيه'),
        'الفرز 04: ' + format_count(total + 4, 'أمر'),
        'الإخفاء 05: ' + format_count(total + 5, 'بطاقة'),
        'الاسترجاع 06: ' + format_count(total + 6, 'ملف'),
        'التأكيد 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_009(entries=None):
    """تقرير حتمي 009 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'تنبيه'),
        'الترتيب 01: ' + format_count(total + 1, 'دقيقة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'رسالة'),
        'الحفظ 03: ' + format_count(total + 3, 'دقيقة'),
        'تم 04: ' + format_count(total + 4, 'مهمة'),
        'البحث 05: ' + format_count(total + 5, 'تنبيه'),
        'التوسيع 06: ' + format_count(total + 6, 'مهمة'),
        'الترتيب 07: ' + format_count(total + 7, 'بطاقة'),
        'الاسترجاع 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_010(entries=None):
    """تقرير حتمي 010 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'تنبيه'),
        'التراجع 01: ' + format_count(total + 1, 'ملف'),
        'الترتيب 02: ' + format_count(total + 2, 'بطاقة'),
        'الملخص 03: ' + format_count(total + 3, 'دقيقة'),
        'التوسيع 04: ' + format_count(total + 4, 'تنبيه'),
        'الإجراء 05: ' + format_count(total + 5, 'مهمة'),
        'أقل 06: ' + format_count(total + 6, 'تنبيه'),
        'الاسترجاع 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_011(entries=None):
    """تقرير حتمي 011 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'ملف'),
        'التوسيع 01: ' + format_count(total + 1, 'بطاقة'),
        'المسح 02: ' + format_count(total + 2, 'دقيقة'),
        'الطي 03: ' + format_count(total + 3, 'بطاقة'),
        'التفاصيل 04: ' + format_count(total + 4, 'مهمة'),
        'التأكيد 05: ' + format_count(total + 5, 'بطاقة'),
        'أقل 06: ' + format_count(total + 6, 'مهمة'),
        'المسح 07: ' + format_count(total + 7, 'ملف'),
        'الاسترجاع 08: ' + format_count(total + 8, 'ملف'),
        'الاسترجاع 09: ' + format_count(total + 9, 'أمر'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_012(entries=None):
    """تقرير حتمي 012 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'ملف'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'تنبيه'),
        'التحديث 02: ' + format_count(total + 2, 'مهمة'),
        'تم 03: ' + format_count(total + 3, 'سطر'),
        'البحث 04: ' + format_count(total + 4, 'أمر'),
        'فشل 05: ' + format_count(total + 5, 'رسالة'),
        'التوسيع 06: ' + format_count(total + 6, 'ملف'),
        'الإجراء 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_013(entries=None):
    """تقرير حتمي 013 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'تنبيه'),
        'الاسترجاع 01: ' + format_count(total + 1, 'مهمة'),
        'التأكيد 02: ' + format_count(total + 2, 'بطاقة'),
        'التأكيد 03: ' + format_count(total + 3, 'ملف'),
        'الملخص 04: ' + format_count(total + 4, 'سطر'),
        'الاسترجاع 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_014(entries=None):
    """تقرير حتمي 014 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'مهمة'),
        'التفاصيل 01: ' + format_count(total + 1, 'تنبيه'),
        'الفرز 02: ' + format_count(total + 2, 'رسالة'),
        'الحفظ 03: ' + format_count(total + 3, 'دقيقة'),
        'التأكيد 04: ' + format_count(total + 4, 'رسالة'),
        'التأكيد 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_015(entries=None):
    """تقرير حتمي 015 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'بطاقة'),
        'الحفظ 01: ' + format_count(total + 1, 'ملف'),
        'الاسترجاع 02: ' + format_count(total + 2, 'دقيقة'),
        'الطي 03: ' + format_count(total + 3, 'ملف'),
        'أقل 04: ' + format_count(total + 4, 'تنبيه'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_016(entries=None):
    """تقرير حتمي 016 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'تنبيه'),
        'الحفظ 01: ' + format_count(total + 1, 'سطر'),
        'المزيد 02: ' + format_count(total + 2, 'تنبيه'),
        'الملخص 03: ' + format_count(total + 3, 'مهمة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_017(entries=None):
    """تقرير حتمي 017 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'دقيقة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'أمر'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'أمر'),
        'التراجع 03: ' + format_count(total + 3, 'سطر'),
        'التراجع 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_018(entries=None):
    """تقرير حتمي 018 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'بطاقة'),
        'الملخص 01: ' + format_count(total + 1, 'سطر'),
        'الإخفاء 02: ' + format_count(total + 2, 'ملف'),
        'أقل 03: ' + format_count(total + 3, 'سطر'),
        'تم 04: ' + format_count(total + 4, 'مهمة'),
        'المزيد 05: ' + format_count(total + 5, 'دقيقة'),
        'البحث 06: ' + format_count(total + 6, 'مهمة'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_019(entries=None):
    """تقرير حتمي 019 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'بطاقة'),
        'البحث 01: ' + format_count(total + 1, 'سطر'),
        'التصفية 02: ' + format_count(total + 2, 'أمر'),
        'المسح 03: ' + format_count(total + 3, 'بطاقة'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'تنبيه'),
        'العرض 05: ' + format_count(total + 5, 'تنبيه'),
        'تم 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_020(entries=None):
    """تقرير حتمي 020 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'دقيقة'),
        'التفاصيل 01: ' + format_count(total + 1, 'تنبيه'),
        'الطي 02: ' + format_count(total + 2, 'سطر'),
        'التأكيد 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_021(entries=None):
    """تقرير حتمي 021 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'دقيقة'),
        'العرض 01: ' + format_count(total + 1, 'رسالة'),
        'التوسيع 02: ' + format_count(total + 2, 'دقيقة'),
        'فشل 03: ' + format_count(total + 3, 'مهمة'),
        'الاسترجاع 04: ' + format_count(total + 4, 'أمر'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'سطر'),
        'الترتيب 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_022(entries=None):
    """تقرير حتمي 022 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'ملف'),
        'الاسترجاع 01: ' + format_count(total + 1, 'دقيقة'),
        'الطي 02: ' + format_count(total + 2, 'تنبيه'),
        'الترتيب 03: ' + format_count(total + 3, 'دقيقة'),
        'المزيد 04: ' + format_count(total + 4, 'دقيقة'),
        'الحالة 05: ' + format_count(total + 5, 'دقيقة'),
        'تم 06: ' + format_count(total + 6, 'سطر'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'ملف'),
        'بانتظار المراجعة 08: ' + format_count(total + 8, 'أمر'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_023(entries=None):
    """تقرير حتمي 023 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'مهمة'),
        'الإجراء 01: ' + format_count(total + 1, 'رسالة'),
        'التأكيد 02: ' + format_count(total + 2, 'بطاقة'),
        'تم 03: ' + format_count(total + 3, 'تنبيه'),
        'المسح 04: ' + format_count(total + 4, 'ملف'),
        'المزيد 05: ' + format_count(total + 5, 'أمر'),
        'التأكيد 06: ' + format_count(total + 6, 'مهمة'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'أمر'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_024(entries=None):
    """تقرير حتمي 024 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'سطر'),
        'التوسيع 01: ' + format_count(total + 1, 'مهمة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'سطر'),
        'المزيد 03: ' + format_count(total + 3, 'بطاقة'),
        'التوسيع 04: ' + format_count(total + 4, 'ملف'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_025(entries=None):
    """تقرير حتمي 025 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'ملف'),
        'فشل 01: ' + format_count(total + 1, 'سطر'),
        'الترتيب 02: ' + format_count(total + 2, 'ملف'),
        'العرض 03: ' + format_count(total + 3, 'تنبيه'),
        'الطي 04: ' + format_count(total + 4, 'بطاقة'),
        'تم 05: ' + format_count(total + 5, 'تنبيه'),
        'الملخص 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_026(entries=None):
    """تقرير حتمي 026 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'رسالة'),
        'الفرز 01: ' + format_count(total + 1, 'أمر'),
        'الفرز 02: ' + format_count(total + 2, 'دقيقة'),
        'الإخفاء 03: ' + format_count(total + 3, 'بطاقة'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'بطاقة'),
        'الحفظ 05: ' + format_count(total + 5, 'سطر'),
        'التوسيع 06: ' + format_count(total + 6, 'ملف'),
        'التفاصيل 07: ' + format_count(total + 7, 'مهمة'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_browser_027(entries=None):
    """تقرير حتمي 027 لمساحة الأرشيف — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'سطر'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'تنبيه'),
        'التأكيد 02: ' + format_count(total + 2, 'ملف'),
        'الإجراء 03: ' + format_count(total + 3, 'مهمة'),
        'الإجراء 04: ' + format_count(total + 4, 'أمر'),
        'الإخفاء 05: ' + format_count(total + 5, 'رسالة'),
        'التحديث 06: ' + format_count(total + 6, 'دقيقة'),
        'التصفية 07: ' + format_count(total + 7, 'دقيقة'),
        'الإجراء 08: ' + format_count(total + 8, 'مهمة'),
        'التحديث 09: ' + format_count(total + 9, 'بطاقة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'ArchiveBrowser00Card', 'ArchiveBrowser01Card', 'ArchiveBrowser02Card', '_report_browser_001', '_report_browser_002', '_report_browser_003', '_report_browser_004', '_report_browser_005', '_report_browser_006', '_report_browser_007', '_report_browser_008', '_report_browser_009', '_report_browser_010', '_report_browser_011', '_report_browser_012', '_report_browser_013', '_report_browser_014', '_report_browser_015', '_report_browser_016', '_report_browser_017', '_report_browser_018', '_report_browser_019', '_report_browser_020', '_report_browser_021', '_report_browser_022', '_report_browser_023', '_report_browser_024', '_report_browser_025', '_report_browser_026', '_report_browser_027']
