# -*- coding: utf-8 -*-
"""مكونات واجهة مركز التنبيهات — حزمة digest رقم 17.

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
DEFAULTS = {'الطي': 12, 'المزيد': 23, 'أقل': 48, 'التراجع': 58, 'التوسيع': 67, 'جارٍ_التنفيذ': 99, 'المسح': 36}
LABELS = {'action': 'العرض', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'مهمة'}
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


class Notifications_centerDigest00Card(QFrame):
    """بطاقة مركز التنبيهات — digest، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='مركز التنبيهات · digest 17 · المزيد'):
        super().__init__(parent)
        self.setObjectName('luna_gen_notifications_center_digest_17_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'digest'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_notifications_center_digest_17_00_header')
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


class Notifications_centerDigest01Card(QFrame):
    """بطاقة مركز التنبيهات — digest، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='مركز التنبيهات · digest 17 · المزيد'):
        super().__init__(parent)
        self.setObjectName('luna_gen_notifications_center_digest_17_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'digest'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_notifications_center_digest_17_01_header')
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


class Notifications_centerDigest02Card(QFrame):
    """بطاقة مركز التنبيهات — digest، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='مركز التنبيهات · digest 17 · الحالة'):
        super().__init__(parent)
        self.setObjectName('luna_gen_notifications_center_digest_17_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'digest'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_notifications_center_digest_17_02_header')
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



def _report_digest_001(entries=None):
    """تقرير حتمي 001 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'تنبيه'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'تنبيه'),
        'التأكيد 02: ' + format_count(total + 2, 'أمر'),
        'الإجراء 03: ' + format_count(total + 3, 'تنبيه'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_002(entries=None):
    """تقرير حتمي 002 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'مهمة'),
        'التأكيد 01: ' + format_count(total + 1, 'بطاقة'),
        'الحالة 02: ' + format_count(total + 2, 'رسالة'),
        'التفاصيل 03: ' + format_count(total + 3, 'دقيقة'),
        'الملخص 04: ' + format_count(total + 4, 'تنبيه'),
        'الحفظ 05: ' + format_count(total + 5, 'ملف'),
        'فشل 06: ' + format_count(total + 6, 'سطر'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_003(entries=None):
    """تقرير حتمي 003 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'ملف'),
        'المسح 01: ' + format_count(total + 1, 'دقيقة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'تنبيه'),
        'الاسترجاع 03: ' + format_count(total + 3, 'بطاقة'),
        'أقل 04: ' + format_count(total + 4, 'رسالة'),
        'التوسيع 05: ' + format_count(total + 5, 'مهمة'),
        'التوسيع 06: ' + format_count(total + 6, 'مهمة'),
        'بانتظار المراجعة 07: ' + format_count(total + 7, 'أمر'),
        'التحديث 08: ' + format_count(total + 8, 'ملف'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_004(entries=None):
    """تقرير حتمي 004 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'رسالة'),
        'التفاصيل 01: ' + format_count(total + 1, 'رسالة'),
        'التأكيد 02: ' + format_count(total + 2, 'بطاقة'),
        'التأكيد 03: ' + format_count(total + 3, 'سطر'),
        'التراجع 04: ' + format_count(total + 4, 'دقيقة'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'رسالة'),
        'أقل 06: ' + format_count(total + 6, 'تنبيه'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_005(entries=None):
    """تقرير حتمي 005 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'سطر'),
        'الطي 01: ' + format_count(total + 1, 'سطر'),
        'البحث 02: ' + format_count(total + 2, 'بطاقة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'أمر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_006(entries=None):
    """تقرير حتمي 006 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'ملف'),
        'التصفية 01: ' + format_count(total + 1, 'دقيقة'),
        'أقل 02: ' + format_count(total + 2, 'مهمة'),
        'العرض 03: ' + format_count(total + 3, 'رسالة'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'تنبيه'),
        'الترتيب 05: ' + format_count(total + 5, 'رسالة'),
        'الاسترجاع 06: ' + format_count(total + 6, 'مهمة'),
        'البحث 07: ' + format_count(total + 7, 'سطر'),
        'جارٍ التنفيذ 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_007(entries=None):
    """تقرير حتمي 007 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'أمر'),
        'الطي 01: ' + format_count(total + 1, 'مهمة'),
        'الحفظ 02: ' + format_count(total + 2, 'تنبيه'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'رسالة'),
        'التفاصيل 04: ' + format_count(total + 4, 'دقيقة'),
        'الترتيب 05: ' + format_count(total + 5, 'أمر'),
        'العرض 06: ' + format_count(total + 6, 'ملف'),
        'الإجراء 07: ' + format_count(total + 7, 'ملف'),
        'فشل 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_008(entries=None):
    """تقرير حتمي 008 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'بطاقة'),
        'التفاصيل 01: ' + format_count(total + 1, 'سطر'),
        'التوسيع 02: ' + format_count(total + 2, 'دقيقة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'تنبيه'),
        'الإخفاء 04: ' + format_count(total + 4, 'دقيقة'),
        'الحالة 05: ' + format_count(total + 5, 'دقيقة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_009(entries=None):
    """تقرير حتمي 009 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'رسالة'),
        'الترتيب 01: ' + format_count(total + 1, 'تنبيه'),
        'الترتيب 02: ' + format_count(total + 2, 'تنبيه'),
        'تم 03: ' + format_count(total + 3, 'ملف'),
        'الترتيب 04: ' + format_count(total + 4, 'ملف'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_010(entries=None):
    """تقرير حتمي 010 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'بطاقة'),
        'التحديث 01: ' + format_count(total + 1, 'تنبيه'),
        'فشل 02: ' + format_count(total + 2, 'تنبيه'),
        'التفاصيل 03: ' + format_count(total + 3, 'مهمة'),
        'التصفية 04: ' + format_count(total + 4, 'سطر'),
        'الفرز 05: ' + format_count(total + 5, 'أمر'),
        'الملخص 06: ' + format_count(total + 6, 'مهمة'),
        'التأكيد 07: ' + format_count(total + 7, 'أمر'),
        'الفرز 08: ' + format_count(total + 8, 'رسالة'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_011(entries=None):
    """تقرير حتمي 011 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'بطاقة'),
        'المسح 01: ' + format_count(total + 1, 'ملف'),
        'الملخص 02: ' + format_count(total + 2, 'بطاقة'),
        'الفرز 03: ' + format_count(total + 3, 'أمر'),
        'التراجع 04: ' + format_count(total + 4, 'مهمة'),
        'الفرز 05: ' + format_count(total + 5, 'بطاقة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_012(entries=None):
    """تقرير حتمي 012 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'بطاقة'),
        'الحالة 01: ' + format_count(total + 1, 'رسالة'),
        'الترتيب 02: ' + format_count(total + 2, 'أمر'),
        'المسح 03: ' + format_count(total + 3, 'رسالة'),
        'أقل 04: ' + format_count(total + 4, 'دقيقة'),
        'تم 05: ' + format_count(total + 5, 'أمر'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_013(entries=None):
    """تقرير حتمي 013 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'أمر'),
        'الترتيب 01: ' + format_count(total + 1, 'أمر'),
        'الإخفاء 02: ' + format_count(total + 2, 'تنبيه'),
        'التأكيد 03: ' + format_count(total + 3, 'مهمة'),
        'أقل 04: ' + format_count(total + 4, 'ملف'),
        'التراجع 05: ' + format_count(total + 5, 'تنبيه'),
        'الفرز 06: ' + format_count(total + 6, 'تنبيه'),
        'التحديث 07: ' + format_count(total + 7, 'دقيقة'),
        'الاسترجاع 08: ' + format_count(total + 8, 'أمر'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_014(entries=None):
    """تقرير حتمي 014 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإجراء 00: ' + format_count(total + 0, 'أمر'),
        'الإخفاء 01: ' + format_count(total + 1, 'مهمة'),
        'التصفية 02: ' + format_count(total + 2, 'مهمة'),
        'العرض 03: ' + format_count(total + 3, 'دقيقة'),
        'الطي 04: ' + format_count(total + 4, 'مهمة'),
        'التفاصيل 05: ' + format_count(total + 5, 'تنبيه'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_015(entries=None):
    """تقرير حتمي 015 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'تم 00: ' + format_count(total + 0, 'تنبيه'),
        'التصفية 01: ' + format_count(total + 1, 'بطاقة'),
        'الترتيب 02: ' + format_count(total + 2, 'ملف'),
        'الترتيب 03: ' + format_count(total + 3, 'أمر'),
        'المسح 04: ' + format_count(total + 4, 'ملف'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'سطر'),
        'التحديث 06: ' + format_count(total + 6, 'بطاقة'),
        'التوسيع 07: ' + format_count(total + 7, 'رسالة'),
        'جارٍ التنفيذ 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_016(entries=None):
    """تقرير حتمي 016 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'رسالة'),
        'التفاصيل 01: ' + format_count(total + 1, 'مهمة'),
        'التوسيع 02: ' + format_count(total + 2, 'رسالة'),
        'الطي 03: ' + format_count(total + 3, 'بطاقة'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'رسالة'),
        'الحفظ 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_017(entries=None):
    """تقرير حتمي 017 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'بطاقة'),
        'الطي 01: ' + format_count(total + 1, 'دقيقة'),
        'البحث 02: ' + format_count(total + 2, 'دقيقة'),
        'أقل 03: ' + format_count(total + 3, 'سطر'),
        'الاسترجاع 04: ' + format_count(total + 4, 'رسالة'),
        'التحديث 05: ' + format_count(total + 5, 'سطر'),
        'التحديث 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_018(entries=None):
    """تقرير حتمي 018 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'مهمة'),
        'البحث 01: ' + format_count(total + 1, 'بطاقة'),
        'الإجراء 02: ' + format_count(total + 2, 'دقيقة'),
        'الإجراء 03: ' + format_count(total + 3, 'تنبيه'),
        'التفاصيل 04: ' + format_count(total + 4, 'بطاقة'),
        'التفاصيل 05: ' + format_count(total + 5, 'مهمة'),
        'التحديث 06: ' + format_count(total + 6, 'ملف'),
        'الحفظ 07: ' + format_count(total + 7, 'رسالة'),
        'تم 08: ' + format_count(total + 8, 'مهمة'),
        'البحث 09: ' + format_count(total + 9, 'مهمة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_019(entries=None):
    """تقرير حتمي 019 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'دقيقة'),
        'البحث 01: ' + format_count(total + 1, 'تنبيه'),
        'الملخص 02: ' + format_count(total + 2, 'أمر'),
        'الطي 03: ' + format_count(total + 3, 'ملف'),
        'الترتيب 04: ' + format_count(total + 4, 'تنبيه'),
        'أقل 05: ' + format_count(total + 5, 'بطاقة'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'دقيقة'),
        'التفاصيل 07: ' + format_count(total + 7, 'رسالة'),
        'التحديث 08: ' + format_count(total + 8, 'أمر'),
        'بانتظار المراجعة 09: ' + format_count(total + 9, 'بطاقة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_020(entries=None):
    """تقرير حتمي 020 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'مهمة'),
        'الاسترجاع 01: ' + format_count(total + 1, 'أمر'),
        'الفرز 02: ' + format_count(total + 2, 'ملف'),
        'الحفظ 03: ' + format_count(total + 3, 'بطاقة'),
        'أقل 04: ' + format_count(total + 4, 'أمر'),
        'الفرز 05: ' + format_count(total + 5, 'مهمة'),
        'المسح 06: ' + format_count(total + 6, 'مهمة'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_021(entries=None):
    """تقرير حتمي 021 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'ملف'),
        'التفاصيل 01: ' + format_count(total + 1, 'بطاقة'),
        'الإجراء 02: ' + format_count(total + 2, 'تنبيه'),
        'التصفية 03: ' + format_count(total + 3, 'دقيقة'),
        'الطي 04: ' + format_count(total + 4, 'أمر'),
        'المسح 05: ' + format_count(total + 5, 'ملف'),
        'الفرز 06: ' + format_count(total + 6, 'بطاقة'),
        'الإجراء 07: ' + format_count(total + 7, 'تنبيه'),
        'تم 08: ' + format_count(total + 8, 'تنبيه'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_022(entries=None):
    """تقرير حتمي 022 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'رسالة'),
        'الفرز 01: ' + format_count(total + 1, 'أمر'),
        'الإجراء 02: ' + format_count(total + 2, 'بطاقة'),
        'الحالة 03: ' + format_count(total + 3, 'مهمة'),
        'التفاصيل 04: ' + format_count(total + 4, 'تنبيه'),
        'الاسترجاع 05: ' + format_count(total + 5, 'ملف'),
        'الطي 06: ' + format_count(total + 6, 'أمر'),
        'الحالة 07: ' + format_count(total + 7, 'دقيقة'),
        'المزيد 08: ' + format_count(total + 8, 'بطاقة'),
        'بانتظار المراجعة 09: ' + format_count(total + 9, 'بطاقة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_023(entries=None):
    """تقرير حتمي 023 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'ملف'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'رسالة'),
        'الفرز 02: ' + format_count(total + 2, 'رسالة'),
        'التأكيد 03: ' + format_count(total + 3, 'ملف'),
        'الملخص 04: ' + format_count(total + 4, 'دقيقة'),
        'المسح 05: ' + format_count(total + 5, 'أمر'),
        'التأكيد 06: ' + format_count(total + 6, 'تنبيه'),
        'التحديث 07: ' + format_count(total + 7, 'أمر'),
        'فشل 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_024(entries=None):
    """تقرير حتمي 024 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'ملف'),
        'الفرز 01: ' + format_count(total + 1, 'تنبيه'),
        'التأكيد 02: ' + format_count(total + 2, 'بطاقة'),
        'المسح 03: ' + format_count(total + 3, 'رسالة'),
        'العرض 04: ' + format_count(total + 4, 'دقيقة'),
        'التحديث 05: ' + format_count(total + 5, 'مهمة'),
        'فشل 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_025(entries=None):
    """تقرير حتمي 025 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'أمر'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'بطاقة'),
        'الحالة 02: ' + format_count(total + 2, 'سطر'),
        'البحث 03: ' + format_count(total + 3, 'دقيقة'),
        'التفاصيل 04: ' + format_count(total + 4, 'بطاقة'),
        'تم 05: ' + format_count(total + 5, 'ملف'),
        'الاسترجاع 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_026(entries=None):
    """تقرير حتمي 026 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'بطاقة'),
        'الترتيب 01: ' + format_count(total + 1, 'رسالة'),
        'العرض 02: ' + format_count(total + 2, 'رسالة'),
        'المسح 03: ' + format_count(total + 3, 'تنبيه'),
        'الاسترجاع 04: ' + format_count(total + 4, 'سطر'),
        'الملخص 05: ' + format_count(total + 5, 'ملف'),
        'البحث 06: ' + format_count(total + 6, 'مهمة'),
        'فشل 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_digest_027(entries=None):
    """تقرير حتمي 027 لمساحة مركز التنبيهات — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'مهمة'),
        'الملخص 01: ' + format_count(total + 1, 'رسالة'),
        'الإخفاء 02: ' + format_count(total + 2, 'رسالة'),
        'الفرز 03: ' + format_count(total + 3, 'ملف'),
        'المزيد 04: ' + format_count(total + 4, 'أمر'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'دقيقة'),
        'التوسيع 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'Notifications_centerDigest00Card', 'Notifications_centerDigest01Card', 'Notifications_centerDigest02Card', '_report_digest_001', '_report_digest_002', '_report_digest_003', '_report_digest_004', '_report_digest_005', '_report_digest_006', '_report_digest_007', '_report_digest_008', '_report_digest_009', '_report_digest_010', '_report_digest_011', '_report_digest_012', '_report_digest_013', '_report_digest_014', '_report_digest_015', '_report_digest_016', '_report_digest_017', '_report_digest_018', '_report_digest_019', '_report_digest_020', '_report_digest_021', '_report_digest_022', '_report_digest_023', '_report_digest_024', '_report_digest_025', '_report_digest_026', '_report_digest_027']
