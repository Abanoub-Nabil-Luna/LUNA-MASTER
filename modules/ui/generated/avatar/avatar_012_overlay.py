# -*- coding: utf-8 -*-
"""مكونات واجهة الأفاتار — حزمة overlay رقم 12.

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
DEFAULTS = {'التصفية': 30, 'الحالة': 20, 'التفاصيل': 30, 'الإخفاء': 41, 'العرض': 20, 'جارٍ_التنفيذ': 63}
LABELS = {'action': 'الترتيب', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'بطاقة'}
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


class AvatarOverlay00Card(QFrame):
    """بطاقة الأفاتار — overlay، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الأفاتار · overlay 12 · أقل'):
        super().__init__(parent)
        self.setObjectName('luna_gen_avatar_overlay_12_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'overlay'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_avatar_overlay_12_00_header')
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


class AvatarOverlay01Card(QFrame):
    """بطاقة الأفاتار — overlay، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الأفاتار · overlay 12 · بانتظار المراجعة'):
        super().__init__(parent)
        self.setObjectName('luna_gen_avatar_overlay_12_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'overlay'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_avatar_overlay_12_01_header')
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


class AvatarOverlay02Card(QFrame):
    """بطاقة الأفاتار — overlay، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='الأفاتار · overlay 12 · الترتيب'):
        super().__init__(parent)
        self.setObjectName('luna_gen_avatar_overlay_12_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'overlay'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_avatar_overlay_12_02_header')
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



def _report_overlay_001(entries=None):
    """تقرير حتمي 001 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'بطاقة'),
        'البحث 01: ' + format_count(total + 1, 'بطاقة'),
        'الملخص 02: ' + format_count(total + 2, 'رسالة'),
        'البحث 03: ' + format_count(total + 3, 'سطر'),
        'التراجع 04: ' + format_count(total + 4, 'دقيقة'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'رسالة'),
        'الترتيب 06: ' + format_count(total + 6, 'أمر'),
        'الإخفاء 07: ' + format_count(total + 7, 'تنبيه'),
        'الحالة 08: ' + format_count(total + 8, 'رسالة'),
        'التصفية 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_002(entries=None):
    """تقرير حتمي 002 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'أمر'),
        'الحالة 01: ' + format_count(total + 1, 'رسالة'),
        'البحث 02: ' + format_count(total + 2, 'رسالة'),
        'التراجع 03: ' + format_count(total + 3, 'رسالة'),
        'التوسيع 04: ' + format_count(total + 4, 'ملف'),
        'الترتيب 05: ' + format_count(total + 5, 'دقيقة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_003(entries=None):
    """تقرير حتمي 003 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'تنبيه'),
        'التفاصيل 01: ' + format_count(total + 1, 'دقيقة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'ملف'),
        'المزيد 03: ' + format_count(total + 3, 'ملف'),
        'المزيد 04: ' + format_count(total + 4, 'رسالة'),
        'التأكيد 05: ' + format_count(total + 5, 'مهمة'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'سطر'),
        'الفرز 07: ' + format_count(total + 7, 'تنبيه'),
        'فشل 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_004(entries=None):
    """تقرير حتمي 004 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'أمر'),
        'الحفظ 01: ' + format_count(total + 1, 'سطر'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'أمر'),
        'المزيد 03: ' + format_count(total + 3, 'سطر'),
        'الملخص 04: ' + format_count(total + 4, 'تنبيه'),
        'الفرز 05: ' + format_count(total + 5, 'مهمة'),
        'التراجع 06: ' + format_count(total + 6, 'رسالة'),
        'الإخفاء 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_005(entries=None):
    """تقرير حتمي 005 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'مهمة'),
        'الحالة 01: ' + format_count(total + 1, 'أمر'),
        'التحديث 02: ' + format_count(total + 2, 'مهمة'),
        'الترتيب 03: ' + format_count(total + 3, 'بطاقة'),
        'تم 04: ' + format_count(total + 4, 'تنبيه'),
        'تم 05: ' + format_count(total + 5, 'دقيقة'),
        'التوسيع 06: ' + format_count(total + 6, 'دقيقة'),
        'الفرز 07: ' + format_count(total + 7, 'مهمة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_006(entries=None):
    """تقرير حتمي 006 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'مهمة'),
        'جارٍ التنفيذ 01: ' + format_count(total + 1, 'دقيقة'),
        'التحديث 02: ' + format_count(total + 2, 'رسالة'),
        'المزيد 03: ' + format_count(total + 3, 'دقيقة'),
        'المزيد 04: ' + format_count(total + 4, 'دقيقة'),
        'الفرز 05: ' + format_count(total + 5, 'بطاقة'),
        'الاسترجاع 06: ' + format_count(total + 6, 'بطاقة'),
        'الإخفاء 07: ' + format_count(total + 7, 'سطر'),
        'أقل 08: ' + format_count(total + 8, 'ملف'),
        'بانتظار المراجعة 09: ' + format_count(total + 9, 'مهمة'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_007(entries=None):
    """تقرير حتمي 007 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'رسالة'),
        'العرض 01: ' + format_count(total + 1, 'دقيقة'),
        'الإجراء 02: ' + format_count(total + 2, 'سطر'),
        'الإجراء 03: ' + format_count(total + 3, 'أمر'),
        'التراجع 04: ' + format_count(total + 4, 'رسالة'),
        'الإخفاء 05: ' + format_count(total + 5, 'بطاقة'),
        'الطي 06: ' + format_count(total + 6, 'ملف'),
        'أقل 07: ' + format_count(total + 7, 'تنبيه'),
        'جارٍ التنفيذ 08: ' + format_count(total + 8, 'تنبيه'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_008(entries=None):
    """تقرير حتمي 008 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'دقيقة'),
        'التراجع 01: ' + format_count(total + 1, 'أمر'),
        'أقل 02: ' + format_count(total + 2, 'رسالة'),
        'الطي 03: ' + format_count(total + 3, 'مهمة'),
        'البحث 04: ' + format_count(total + 4, 'دقيقة'),
        'الاسترجاع 05: ' + format_count(total + 5, 'تنبيه'),
        'التحديث 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_009(entries=None):
    """تقرير حتمي 009 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الإخفاء 00: ' + format_count(total + 0, 'سطر'),
        'المزيد 01: ' + format_count(total + 1, 'مهمة'),
        'التراجع 02: ' + format_count(total + 2, 'رسالة'),
        'فشل 03: ' + format_count(total + 3, 'مهمة'),
        'التفاصيل 04: ' + format_count(total + 4, 'أمر'),
        'العرض 05: ' + format_count(total + 5, 'مهمة'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'ملف'),
        'التصفية 07: ' + format_count(total + 7, 'أمر'),
        'البحث 08: ' + format_count(total + 8, 'مهمة'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_010(entries=None):
    """تقرير حتمي 010 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'بطاقة'),
        'التفاصيل 01: ' + format_count(total + 1, 'سطر'),
        'المسح 02: ' + format_count(total + 2, 'تنبيه'),
        'المسح 03: ' + format_count(total + 3, 'سطر'),
        'البحث 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_011(entries=None):
    """تقرير حتمي 011 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'أمر'),
        'الفرز 01: ' + format_count(total + 1, 'بطاقة'),
        'فشل 02: ' + format_count(total + 2, 'سطر'),
        'الطي 03: ' + format_count(total + 3, 'مهمة'),
        'أقل 04: ' + format_count(total + 4, 'دقيقة'),
        'الإجراء 05: ' + format_count(total + 5, 'أمر'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'بطاقة'),
        'الملخص 07: ' + format_count(total + 7, 'دقيقة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_012(entries=None):
    """تقرير حتمي 012 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'دقيقة'),
        'التراجع 01: ' + format_count(total + 1, 'بطاقة'),
        'الحفظ 02: ' + format_count(total + 2, 'أمر'),
        'العرض 03: ' + format_count(total + 3, 'تنبيه'),
        'الحفظ 04: ' + format_count(total + 4, 'مهمة'),
        'تم 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_013(entries=None):
    """تقرير حتمي 013 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'العرض 00: ' + format_count(total + 0, 'سطر'),
        'الترتيب 01: ' + format_count(total + 1, 'مهمة'),
        'الفرز 02: ' + format_count(total + 2, 'ملف'),
        'أقل 03: ' + format_count(total + 3, 'أمر'),
        'التراجع 04: ' + format_count(total + 4, 'مهمة'),
        'الترتيب 05: ' + format_count(total + 5, 'مهمة'),
        'العرض 06: ' + format_count(total + 6, 'مهمة'),
        'التراجع 07: ' + format_count(total + 7, 'بطاقة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_014(entries=None):
    """تقرير حتمي 014 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'سطر'),
        'الاسترجاع 01: ' + format_count(total + 1, 'ملف'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'أمر'),
        'التوسيع 03: ' + format_count(total + 3, 'ملف'),
        'الإجراء 04: ' + format_count(total + 4, 'تنبيه'),
        'التأكيد 05: ' + format_count(total + 5, 'تنبيه'),
        'البحث 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_015(entries=None):
    """تقرير حتمي 015 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'سطر'),
        'التحديث 01: ' + format_count(total + 1, 'تنبيه'),
        'العرض 02: ' + format_count(total + 2, 'بطاقة'),
        'الترتيب 03: ' + format_count(total + 3, 'ملف'),
        'التصفية 04: ' + format_count(total + 4, 'ملف'),
        'الطي 05: ' + format_count(total + 5, 'دقيقة'),
        'التفاصيل 06: ' + format_count(total + 6, 'بطاقة'),
        'أقل 07: ' + format_count(total + 7, 'سطر'),
        'المزيد 08: ' + format_count(total + 8, 'مهمة'),
        'التوسيع 09: ' + format_count(total + 9, 'بطاقة'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_016(entries=None):
    """تقرير حتمي 016 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التحديث 00: ' + format_count(total + 0, 'تنبيه'),
        'المزيد 01: ' + format_count(total + 1, 'دقيقة'),
        'الفرز 02: ' + format_count(total + 2, 'مهمة'),
        'تم 03: ' + format_count(total + 3, 'سطر'),
        'الإجراء 04: ' + format_count(total + 4, 'ملف'),
        'البحث 05: ' + format_count(total + 5, 'سطر'),
        'التحديث 06: ' + format_count(total + 6, 'تنبيه'),
        'التأكيد 07: ' + format_count(total + 7, 'أمر'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_017(entries=None):
    """تقرير حتمي 017 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'بطاقة'),
        'فشل 01: ' + format_count(total + 1, 'ملف'),
        'المزيد 02: ' + format_count(total + 2, 'رسالة'),
        'التراجع 03: ' + format_count(total + 3, 'تنبيه'),
        'المسح 04: ' + format_count(total + 4, 'مهمة'),
        'التأكيد 05: ' + format_count(total + 5, 'أمر'),
        'تم 06: ' + format_count(total + 6, 'رسالة'),
        'الملخص 07: ' + format_count(total + 7, 'دقيقة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_018(entries=None):
    """تقرير حتمي 018 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'ملف'),
        'التصفية 01: ' + format_count(total + 1, 'سطر'),
        'تم 02: ' + format_count(total + 2, 'سطر'),
        'المسح 03: ' + format_count(total + 3, 'بطاقة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_019(entries=None):
    """تقرير حتمي 019 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'أمر'),
        'التراجع 01: ' + format_count(total + 1, 'رسالة'),
        'التحديث 02: ' + format_count(total + 2, 'دقيقة'),
        'فشل 03: ' + format_count(total + 3, 'ملف'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'سطر'),
        'تم 05: ' + format_count(total + 5, 'دقيقة'),
        'الفرز 06: ' + format_count(total + 6, 'أمر'),
        'الإخفاء 07: ' + format_count(total + 7, 'ملف'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_020(entries=None):
    """تقرير حتمي 020 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'فشل 00: ' + format_count(total + 0, 'تنبيه'),
        'الملخص 01: ' + format_count(total + 1, 'دقيقة'),
        'الإخفاء 02: ' + format_count(total + 2, 'رسالة'),
        'فشل 03: ' + format_count(total + 3, 'مهمة'),
        'فشل 04: ' + format_count(total + 4, 'ملف'),
        'الطي 05: ' + format_count(total + 5, 'سطر'),
        'التراجع 06: ' + format_count(total + 6, 'رسالة'),
        'الإجراء 07: ' + format_count(total + 7, 'بطاقة'),
        'الحفظ 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_021(entries=None):
    """تقرير حتمي 021 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'سطر'),
        'الطي 01: ' + format_count(total + 1, 'مهمة'),
        'الترتيب 02: ' + format_count(total + 2, 'تنبيه'),
        'الحفظ 03: ' + format_count(total + 3, 'ملف'),
        'الحالة 04: ' + format_count(total + 4, 'مهمة'),
        'المسح 05: ' + format_count(total + 5, 'أمر'),
        'التحديث 06: ' + format_count(total + 6, 'ملف'),
        'الفرز 07: ' + format_count(total + 7, 'رسالة'),
        'الفرز 08: ' + format_count(total + 8, 'دقيقة'),
        'الفرز 09: ' + format_count(total + 9, 'ملف'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_022(entries=None):
    """تقرير حتمي 022 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'مهمة'),
        'التصفية 01: ' + format_count(total + 1, 'أمر'),
        'الطي 02: ' + format_count(total + 2, 'أمر'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'رسالة'),
        'الفرز 04: ' + format_count(total + 4, 'بطاقة'),
        'التأكيد 05: ' + format_count(total + 5, 'تنبيه'),
        'العرض 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_023(entries=None):
    """تقرير حتمي 023 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'بطاقة'),
        'التأكيد 01: ' + format_count(total + 1, 'رسالة'),
        'تم 02: ' + format_count(total + 2, 'تنبيه'),
        'التوسيع 03: ' + format_count(total + 3, 'رسالة'),
        'التراجع 04: ' + format_count(total + 4, 'بطاقة'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'تنبيه'),
        'الحفظ 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_024(entries=None):
    """تقرير حتمي 024 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'ملف'),
        'التراجع 01: ' + format_count(total + 1, 'أمر'),
        'العرض 02: ' + format_count(total + 2, 'أمر'),
        'التأكيد 03: ' + format_count(total + 3, 'تنبيه'),
        'الطي 04: ' + format_count(total + 4, 'رسالة'),
        'الإجراء 05: ' + format_count(total + 5, 'بطاقة'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_025(entries=None):
    """تقرير حتمي 025 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'رسالة'),
        'المسح 01: ' + format_count(total + 1, 'رسالة'),
        'الإجراء 02: ' + format_count(total + 2, 'مهمة'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'دقيقة'),
        'تم 04: ' + format_count(total + 4, 'بطاقة'),
        'المزيد 05: ' + format_count(total + 5, 'مهمة'),
        'العرض 06: ' + format_count(total + 6, 'رسالة'),
        'الحفظ 07: ' + format_count(total + 7, 'ملف'),
        'المسح 08: ' + format_count(total + 8, 'ملف'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_overlay_026(entries=None):
    """تقرير حتمي 026 لمساحة الأفاتار — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التراجع 00: ' + format_count(total + 0, 'أمر'),
        'التحديث 01: ' + format_count(total + 1, 'دقيقة'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'ملف'),
        'البحث 03: ' + format_count(total + 3, 'أمر'),
        'الإجراء 04: ' + format_count(total + 4, 'بطاقة'),
        'التراجع 05: ' + format_count(total + 5, 'بطاقة'),
        'الملخص 06: ' + format_count(total + 6, 'رسالة'),
        'جارٍ التنفيذ 07: ' + format_count(total + 7, 'مهمة'),
        'الإخفاء 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'التحديث', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'AvatarOverlay00Card', 'AvatarOverlay01Card', 'AvatarOverlay02Card', '_report_overlay_001', '_report_overlay_002', '_report_overlay_003', '_report_overlay_004', '_report_overlay_005', '_report_overlay_006', '_report_overlay_007', '_report_overlay_008', '_report_overlay_009', '_report_overlay_010', '_report_overlay_011', '_report_overlay_012', '_report_overlay_013', '_report_overlay_014', '_report_overlay_015', '_report_overlay_016', '_report_overlay_017', '_report_overlay_018', '_report_overlay_019', '_report_overlay_020', '_report_overlay_021', '_report_overlay_022', '_report_overlay_023', '_report_overlay_024', '_report_overlay_025', '_report_overlay_026']
