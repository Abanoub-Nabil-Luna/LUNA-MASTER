# -*- coding: utf-8 -*-
"""مكونات واجهة مساحات العمل — حزمة focus_mode رقم 24.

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
DEFAULTS = {'التحديث': 27, 'المزيد': 50, 'فشل': 72, 'الملخص': 25, 'الإخفاء': 95}
LABELS = {'action': 'أقل', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'سطر'}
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


class WorkspacesFocusmode00Card(QFrame):
    """بطاقة مساحات العمل — focus_mode، نسخة 00 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='مساحات العمل · focus_mode 24 · التصفية'):
        super().__init__(parent)
        self.setObjectName('luna_gen_workspaces_focus_mode_24_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'focus_mode'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_workspaces_focus_mode_24_00_header')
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


class WorkspacesFocusmode01Card(QFrame):
    """بطاقة مساحات العمل — focus_mode، نسخة 01 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='مساحات العمل · focus_mode 24 · الإخفاء'):
        super().__init__(parent)
        self.setObjectName('luna_gen_workspaces_focus_mode_24_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'focus_mode'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_workspaces_focus_mode_24_01_header')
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


class WorkspacesFocusmode02Card(QFrame):
    """بطاقة مساحات العمل — focus_mode، نسخة 02 (مولّدة)."""

    value_changed = Signal(str, object)
    action_requested = Signal(str)

    def __init__(self, parent=None, title='مساحات العمل · focus_mode 24 · التوسيع'):
        super().__init__(parent)
        self.setObjectName('luna_gen_workspaces_focus_mode_24_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'focus_mode'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_workspaces_focus_mode_24_02_header')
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



def _report_focusmode_001(entries=None):
    """تقرير حتمي 001 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التأكيد 00: ' + format_count(total + 0, 'تنبيه'),
        'المزيد 01: ' + format_count(total + 1, 'تنبيه'),
        'المسح 02: ' + format_count(total + 2, 'سطر'),
        'الفرز 03: ' + format_count(total + 3, 'تنبيه'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'تنبيه'),
        'البحث 05: ' + format_count(total + 5, 'أمر'),
        'العرض 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_002(entries=None):
    """تقرير حتمي 002 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'دقيقة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'تنبيه'),
        'الفرز 02: ' + format_count(total + 2, 'رسالة'),
        'التراجع 03: ' + format_count(total + 3, 'ملف'),
        'أقل 04: ' + format_count(total + 4, 'دقيقة'),
        'الترتيب 05: ' + format_count(total + 5, 'مهمة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_003(entries=None):
    """تقرير حتمي 003 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الترتيب 00: ' + format_count(total + 0, 'مهمة'),
        'الحفظ 01: ' + format_count(total + 1, 'مهمة'),
        'الفرز 02: ' + format_count(total + 2, 'بطاقة'),
        'فشل 03: ' + format_count(total + 3, 'رسالة'),
        'الملخص 04: ' + format_count(total + 4, 'مهمة'),
        'تم 05: ' + format_count(total + 5, 'ملف'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_004(entries=None):
    """تقرير حتمي 004 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'دقيقة'),
        'فشل 01: ' + format_count(total + 1, 'ملف'),
        'الإخفاء 02: ' + format_count(total + 2, 'مهمة'),
        'المزيد 03: ' + format_count(total + 3, 'رسالة'),
        'البحث 04: ' + format_count(total + 4, 'بطاقة'),
        'المزيد 05: ' + format_count(total + 5, 'ملف'),
        'المسح 06: ' + format_count(total + 6, 'سطر'),
        'التفاصيل 07: ' + format_count(total + 7, 'مهمة'),
    ]
    return {'key': 'البحث', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_005(entries=None):
    """تقرير حتمي 005 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الطي 00: ' + format_count(total + 0, 'تنبيه'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'ملف'),
        'تم 02: ' + format_count(total + 2, 'ملف'),
        'التراجع 03: ' + format_count(total + 3, 'سطر'),
        'التحديث 04: ' + format_count(total + 4, 'مهمة'),
        'التراجع 05: ' + format_count(total + 5, 'مهمة'),
        'الحفظ 06: ' + format_count(total + 6, 'أمر'),
        'الطي 07: ' + format_count(total + 7, 'أمر'),
        'الفرز 08: ' + format_count(total + 8, 'بطاقة'),
        'المسح 09: ' + format_count(total + 9, 'ملف'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_006(entries=None):
    """تقرير حتمي 006 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'بطاقة'),
        'الحفظ 01: ' + format_count(total + 1, 'ملف'),
        'التفاصيل 02: ' + format_count(total + 2, 'بطاقة'),
        'المسح 03: ' + format_count(total + 3, 'رسالة'),
        'المزيد 04: ' + format_count(total + 4, 'بطاقة'),
        'الإخفاء 05: ' + format_count(total + 5, 'بطاقة'),
        'التفاصيل 06: ' + format_count(total + 6, 'رسالة'),
        'الإخفاء 07: ' + format_count(total + 7, 'مهمة'),
        'جارٍ التنفيذ 08: ' + format_count(total + 8, 'رسالة'),
        'الحفظ 09: ' + format_count(total + 9, 'تنبيه'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_007(entries=None):
    """تقرير حتمي 007 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'البحث 00: ' + format_count(total + 0, 'سطر'),
        'التأكيد 01: ' + format_count(total + 1, 'سطر'),
        'التأكيد 02: ' + format_count(total + 2, 'دقيقة'),
        'البحث 03: ' + format_count(total + 3, 'ملف'),
        'الطي 04: ' + format_count(total + 4, 'أمر'),
        'التأكيد 05: ' + format_count(total + 5, 'ملف'),
        'الإخفاء 06: ' + format_count(total + 6, 'رسالة'),
        'التوسيع 07: ' + format_count(total + 7, 'تنبيه'),
        'تم 08: ' + format_count(total + 8, 'دقيقة'),
        'أقل 09: ' + format_count(total + 9, 'رسالة'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_008(entries=None):
    """تقرير حتمي 008 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التفاصيل 00: ' + format_count(total + 0, 'أمر'),
        'التفاصيل 01: ' + format_count(total + 1, 'دقيقة'),
        'المسح 02: ' + format_count(total + 2, 'دقيقة'),
        'التصفية 03: ' + format_count(total + 3, 'أمر'),
        'الملخص 04: ' + format_count(total + 4, 'بطاقة'),
        'التصفية 05: ' + format_count(total + 5, 'أمر'),
        'التفاصيل 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_009(entries=None):
    """تقرير حتمي 009 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'ملف'),
        'الملخص 01: ' + format_count(total + 1, 'ملف'),
        'التصفية 02: ' + format_count(total + 2, 'أمر'),
        'الملخص 03: ' + format_count(total + 3, 'مهمة'),
        'الإخفاء 04: ' + format_count(total + 4, 'سطر'),
        'البحث 05: ' + format_count(total + 5, 'تنبيه'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_010(entries=None):
    """تقرير حتمي 010 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التصفية 00: ' + format_count(total + 0, 'سطر'),
        'تم 01: ' + format_count(total + 1, 'أمر'),
        'التراجع 02: ' + format_count(total + 2, 'دقيقة'),
        'الفرز 03: ' + format_count(total + 3, 'رسالة'),
        'تم 04: ' + format_count(total + 4, 'بطاقة'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_011(entries=None):
    """تقرير حتمي 011 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحفظ 00: ' + format_count(total + 0, 'مهمة'),
        'الإخفاء 01: ' + format_count(total + 1, 'سطر'),
        'الحالة 02: ' + format_count(total + 2, 'سطر'),
        'تم 03: ' + format_count(total + 3, 'سطر'),
        'الحالة 04: ' + format_count(total + 4, 'رسالة'),
        'التأكيد 05: ' + format_count(total + 5, 'رسالة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_012(entries=None):
    """تقرير حتمي 012 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الحالة 00: ' + format_count(total + 0, 'ملف'),
        'الاسترجاع 01: ' + format_count(total + 1, 'سطر'),
        'الإخفاء 02: ' + format_count(total + 2, 'دقيقة'),
        'الحالة 03: ' + format_count(total + 3, 'رسالة'),
        'التصفية 04: ' + format_count(total + 4, 'دقيقة'),
        'الحفظ 05: ' + format_count(total + 5, 'ملف'),
        'التراجع 06: ' + format_count(total + 6, 'تنبيه'),
        'أقل 07: ' + format_count(total + 7, 'سطر'),
        'الترتيب 08: ' + format_count(total + 8, 'رسالة'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_013(entries=None):
    """تقرير حتمي 013 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'رسالة'),
        'فشل 01: ' + format_count(total + 1, 'مهمة'),
        'التوسيع 02: ' + format_count(total + 2, 'تنبيه'),
        'التراجع 03: ' + format_count(total + 3, 'أمر'),
        'الحفظ 04: ' + format_count(total + 4, 'بطاقة'),
        'الطي 05: ' + format_count(total + 5, 'رسالة'),
        'تم 06: ' + format_count(total + 6, 'ملف'),
        'التراجع 07: ' + format_count(total + 7, 'رسالة'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_014(entries=None):
    """تقرير حتمي 014 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'تنبيه'),
        'التوسيع 01: ' + format_count(total + 1, 'بطاقة'),
        'الطي 02: ' + format_count(total + 2, 'تنبيه'),
        'التأكيد 03: ' + format_count(total + 3, 'رسالة'),
        'التوسيع 04: ' + format_count(total + 4, 'مهمة'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_015(entries=None):
    """تقرير حتمي 015 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المسح 00: ' + format_count(total + 0, 'ملف'),
        'المزيد 01: ' + format_count(total + 1, 'ملف'),
        'المسح 02: ' + format_count(total + 2, 'رسالة'),
        'تم 03: ' + format_count(total + 3, 'بطاقة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_016(entries=None):
    """تقرير حتمي 016 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'التوسيع 00: ' + format_count(total + 0, 'تنبيه'),
        'الاسترجاع 01: ' + format_count(total + 1, 'دقيقة'),
        'العرض 02: ' + format_count(total + 2, 'ملف'),
        'المزيد 03: ' + format_count(total + 3, 'دقيقة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_017(entries=None):
    """تقرير حتمي 017 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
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
        'المزيد 02: ' + format_count(total + 2, 'رسالة'),
        'الفرز 03: ' + format_count(total + 3, 'أمر'),
        'أقل 04: ' + format_count(total + 4, 'سطر'),
        'التصفية 05: ' + format_count(total + 5, 'دقيقة'),
        'الإخفاء 06: ' + format_count(total + 6, 'دقيقة'),
        'التحديث 07: ' + format_count(total + 7, 'سطر'),
        'التحديث 08: ' + format_count(total + 8, 'بطاقة'),
    ]
    return {'key': 'أقل', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_018(entries=None):
    """تقرير حتمي 018 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'دقيقة'),
        'العرض 01: ' + format_count(total + 1, 'رسالة'),
        'التفاصيل 02: ' + format_count(total + 2, 'سطر'),
        'فشل 03: ' + format_count(total + 3, 'سطر'),
        'التوسيع 04: ' + format_count(total + 4, 'دقيقة'),
        'الترتيب 05: ' + format_count(total + 5, 'بطاقة'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_019(entries=None):
    """تقرير حتمي 019 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'دقيقة'),
        'الإخفاء 01: ' + format_count(total + 1, 'سطر'),
        'الإجراء 02: ' + format_count(total + 2, 'رسالة'),
        'الفرز 03: ' + format_count(total + 3, 'بطاقة'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_020(entries=None):
    """تقرير حتمي 020 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'المزيد 00: ' + format_count(total + 0, 'تنبيه'),
        'التوسيع 01: ' + format_count(total + 1, 'بطاقة'),
        'التأكيد 02: ' + format_count(total + 2, 'أمر'),
        'الحالة 03: ' + format_count(total + 3, 'بطاقة'),
        'التحديث 04: ' + format_count(total + 4, 'دقيقة'),
    ]
    return {'key': 'التوسيع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_021(entries=None):
    """تقرير حتمي 021 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'تنبيه'),
        'المسح 01: ' + format_count(total + 1, 'دقيقة'),
        'جارٍ التنفيذ 02: ' + format_count(total + 2, 'بطاقة'),
        'البحث 03: ' + format_count(total + 3, 'تنبيه'),
        'الطي 04: ' + format_count(total + 4, 'سطر'),
        'الملخص 05: ' + format_count(total + 5, 'سطر'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_022(entries=None):
    """تقرير حتمي 022 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'مهمة'),
        'التصفية 01: ' + format_count(total + 1, 'سطر'),
        'العرض 02: ' + format_count(total + 2, 'تنبيه'),
        'الحفظ 03: ' + format_count(total + 3, 'بطاقة'),
        'التراجع 04: ' + format_count(total + 4, 'ملف'),
        'الترتيب 05: ' + format_count(total + 5, 'بطاقة'),
        'تم 06: ' + format_count(total + 6, 'أمر'),
        'الطي 07: ' + format_count(total + 7, 'أمر'),
        'المسح 08: ' + format_count(total + 8, 'رسالة'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_023(entries=None):
    """تقرير حتمي 023 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'أقل 00: ' + format_count(total + 0, 'سطر'),
        'التوسيع 01: ' + format_count(total + 1, 'أمر'),
        'المزيد 02: ' + format_count(total + 2, 'دقيقة'),
        'الحفظ 03: ' + format_count(total + 3, 'تنبيه'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'مهمة'),
        'تم 05: ' + format_count(total + 5, 'ملف'),
        'الحفظ 06: ' + format_count(total + 6, 'ملف'),
        'الإخفاء 07: ' + format_count(total + 7, 'أمر'),
        'التفاصيل 08: ' + format_count(total + 8, 'مهمة'),
    ]
    return {'key': 'الطي', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_024(entries=None):
    """تقرير حتمي 024 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'دقيقة'),
        'المسح 01: ' + format_count(total + 1, 'ملف'),
        'العرض 02: ' + format_count(total + 2, 'دقيقة'),
        'التفاصيل 03: ' + format_count(total + 3, 'تنبيه'),
        'الملخص 04: ' + format_count(total + 4, 'بطاقة'),
        'التراجع 05: ' + format_count(total + 5, 'ملف'),
        'المسح 06: ' + format_count(total + 6, 'سطر'),
        'التوسيع 07: ' + format_count(total + 7, 'رسالة'),
        'الاسترجاع 08: ' + format_count(total + 8, 'دقيقة'),
        'الترتيب 09: ' + format_count(total + 9, 'دقيقة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_025(entries=None):
    """تقرير حتمي 025 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الفرز 00: ' + format_count(total + 0, 'سطر'),
        'التأكيد 01: ' + format_count(total + 1, 'ملف'),
        'التصفية 02: ' + format_count(total + 2, 'أمر'),
        'تم 03: ' + format_count(total + 3, 'مهمة'),
        'الحالة 04: ' + format_count(total + 4, 'مهمة'),
        'المزيد 05: ' + format_count(total + 5, 'دقيقة'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_026(entries=None):
    """تقرير حتمي 026 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'بطاقة'),
        'الحفظ 01: ' + format_count(total + 1, 'ملف'),
        'التوسيع 02: ' + format_count(total + 2, 'ملف'),
        'الحفظ 03: ' + format_count(total + 3, 'دقيقة'),
        'الإجراء 04: ' + format_count(total + 4, 'بطاقة'),
        'المسح 05: ' + format_count(total + 5, 'رسالة'),
        'الحفظ 06: ' + format_count(total + 6, 'أمر'),
    ]
    return {'key': 'الإجراء', 'total': total, 'lines': lines, 'state': state_label(total)}


def _report_focusmode_027(entries=None):
    """تقرير حتمي 027 لمساحة مساحات العمل — يُستخدم في الاختبارات والعرض."""
    data = dict(DEFAULTS if entries is None else entries)
    total = 0
    for k, v in sorted(data.items()):
        if isinstance(v, int):
            total += v % 97
        else:
            total += len(str(v)) % 31
    lines = [
        'الملخص 00: ' + format_count(total + 0, 'ملف'),
        'التفاصيل 01: ' + format_count(total + 1, 'سطر'),
        'العرض 02: ' + format_count(total + 2, 'دقيقة'),
        'الاسترجاع 03: ' + format_count(total + 3, 'بطاقة'),
        'التأكيد 04: ' + format_count(total + 4, 'ملف'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'WorkspacesFocusmode00Card', 'WorkspacesFocusmode01Card', 'WorkspacesFocusmode02Card', '_report_focusmode_001', '_report_focusmode_002', '_report_focusmode_003', '_report_focusmode_004', '_report_focusmode_005', '_report_focusmode_006', '_report_focusmode_007', '_report_focusmode_008', '_report_focusmode_009', '_report_focusmode_010', '_report_focusmode_011', '_report_focusmode_012', '_report_focusmode_013', '_report_focusmode_014', '_report_focusmode_015', '_report_focusmode_016', '_report_focusmode_017', '_report_focusmode_018', '_report_focusmode_019', '_report_focusmode_020', '_report_focusmode_021', '_report_focusmode_022', '_report_focusmode_023', '_report_focusmode_024', '_report_focusmode_025', '_report_focusmode_026', '_report_focusmode_027']
