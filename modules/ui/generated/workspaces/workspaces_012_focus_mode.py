# -*- coding: utf-8 -*-
"""مكونات واجهة مساحات العمل — حزمة focus_mode رقم 12.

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
DEFAULTS = {'الإجراء': 80, 'الإخفاء': 43, 'الحفظ': 3, 'بانتظار_المراجعة': 30}
LABELS = {'action': 'بانتظار المراجعة', 'cancel': 'تراجع', 'hint': 'اكتب هنا…', 'unit': 'رسالة'}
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

    def __init__(self, parent=None, title='مساحات العمل · focus_mode 12 · التراجع'):
        super().__init__(parent)
        self.setObjectName('luna_gen_workspaces_focus_mode_12_00')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'focus_mode'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_workspaces_focus_mode_12_00_header')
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

    def __init__(self, parent=None, title='مساحات العمل · focus_mode 12 · الإخفاء'):
        super().__init__(parent)
        self.setObjectName('luna_gen_workspaces_focus_mode_12_01')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'focus_mode'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_workspaces_focus_mode_12_01_header')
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

    def __init__(self, parent=None, title='مساحات العمل · focus_mode 12 · البحث'):
        super().__init__(parent)
        self.setObjectName('luna_gen_workspaces_focus_mode_12_02')
        self._title = str(title)
        self._entries = dict(DEFAULTS)
        self._mode = 'focus_mode'
        self._pulse = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)
        self.header = QLabel(self._title)
        self.header.setObjectName('luna_gen_workspaces_focus_mode_12_02_header')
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
        'التفاصيل 00: ' + format_count(total + 0, 'سطر'),
        'الحالة 01: ' + format_count(total + 1, 'مهمة'),
        'المزيد 02: ' + format_count(total + 2, 'مهمة'),
        'التفاصيل 03: ' + format_count(total + 3, 'مهمة'),
        'المزيد 04: ' + format_count(total + 4, 'تنبيه'),
        'بانتظار المراجعة 05: ' + format_count(total + 5, 'رسالة'),
        'العرض 06: ' + format_count(total + 6, 'دقيقة'),
        'الترتيب 07: ' + format_count(total + 7, 'أمر'),
        'البحث 08: ' + format_count(total + 8, 'رسالة'),
    ]
    return {'key': 'بانتظار_المراجعة', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'العرض 00: ' + format_count(total + 0, 'تنبيه'),
        'التراجع 01: ' + format_count(total + 1, 'مهمة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'دقيقة'),
        'الطي 03: ' + format_count(total + 3, 'تنبيه'),
        'المسح 04: ' + format_count(total + 4, 'أمر'),
        'الطي 05: ' + format_count(total + 5, 'دقيقة'),
        'الترتيب 06: ' + format_count(total + 6, 'دقيقة'),
        'المزيد 07: ' + format_count(total + 7, 'دقيقة'),
        'الحالة 08: ' + format_count(total + 8, 'دقيقة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'تم 00: ' + format_count(total + 0, 'ملف'),
        'العرض 01: ' + format_count(total + 1, 'تنبيه'),
        'العرض 02: ' + format_count(total + 2, 'تنبيه'),
        'الملخص 03: ' + format_count(total + 3, 'مهمة'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'تنبيه'),
        'الإجراء 05: ' + format_count(total + 5, 'سطر'),
        'الطي 06: ' + format_count(total + 6, 'سطر'),
        'التأكيد 07: ' + format_count(total + 7, 'أمر'),
        'التوسيع 08: ' + format_count(total + 8, 'سطر'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'الفرز 00: ' + format_count(total + 0, 'رسالة'),
        'الحالة 01: ' + format_count(total + 1, 'دقيقة'),
        'التفاصيل 02: ' + format_count(total + 2, 'بطاقة'),
        'الملخص 03: ' + format_count(total + 3, 'سطر'),
    ]
    return {'key': 'التراجع', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'دقيقة'),
        'التوسيع 01: ' + format_count(total + 1, 'رسالة'),
        'العرض 02: ' + format_count(total + 2, 'تنبيه'),
        'المزيد 03: ' + format_count(total + 3, 'أمر'),
        'الحفظ 04: ' + format_count(total + 4, 'مهمة'),
        'الملخص 05: ' + format_count(total + 5, 'تنبيه'),
        'الملخص 06: ' + format_count(total + 6, 'سطر'),
        'أقل 07: ' + format_count(total + 7, 'بطاقة'),
        'جارٍ التنفيذ 08: ' + format_count(total + 8, 'ملف'),
        'الحالة 09: ' + format_count(total + 9, 'ملف'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'التصفية 00: ' + format_count(total + 0, 'رسالة'),
        'الإجراء 01: ' + format_count(total + 1, 'أمر'),
        'الفرز 02: ' + format_count(total + 2, 'مهمة'),
        'الحفظ 03: ' + format_count(total + 3, 'تنبيه'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'الإخفاء 00: ' + format_count(total + 0, 'مهمة'),
        'بانتظار المراجعة 01: ' + format_count(total + 1, 'بطاقة'),
        'المسح 02: ' + format_count(total + 2, 'رسالة'),
        'التصفية 03: ' + format_count(total + 3, 'دقيقة'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'دقيقة'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'الترتيب 00: ' + format_count(total + 0, 'سطر'),
        'الإخفاء 01: ' + format_count(total + 1, 'رسالة'),
        'تم 02: ' + format_count(total + 2, 'دقيقة'),
        'الترتيب 03: ' + format_count(total + 3, 'ملف'),
        'أقل 04: ' + format_count(total + 4, 'رسالة'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'مهمة'),
        'الفرز 06: ' + format_count(total + 6, 'سطر'),
        'الحالة 07: ' + format_count(total + 7, 'دقيقة'),
        'بانتظار المراجعة 08: ' + format_count(total + 8, 'دقيقة'),
        'الترتيب 09: ' + format_count(total + 9, 'رسالة'),
    ]
    return {'key': 'الملخص', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'الطي 00: ' + format_count(total + 0, 'سطر'),
        'الملخص 01: ' + format_count(total + 1, 'سطر'),
        'الطي 02: ' + format_count(total + 2, 'تنبيه'),
        'التصفية 03: ' + format_count(total + 3, 'رسالة'),
        'التصفية 04: ' + format_count(total + 4, 'تنبيه'),
        'الإخفاء 05: ' + format_count(total + 5, 'تنبيه'),
        'التوسيع 06: ' + format_count(total + 6, 'ملف'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'التحديث 00: ' + format_count(total + 0, 'سطر'),
        'التوسيع 01: ' + format_count(total + 1, 'رسالة'),
        'المسح 02: ' + format_count(total + 2, 'ملف'),
        'المزيد 03: ' + format_count(total + 3, 'أمر'),
        'أقل 04: ' + format_count(total + 4, 'تنبيه'),
        'الطي 05: ' + format_count(total + 5, 'دقيقة'),
        'فشل 06: ' + format_count(total + 6, 'تنبيه'),
    ]
    return {'key': 'التأكيد', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'التوسيع 00: ' + format_count(total + 0, 'دقيقة'),
        'الإخفاء 01: ' + format_count(total + 1, 'مهمة'),
        'الاسترجاع 02: ' + format_count(total + 2, 'مهمة'),
        'التفاصيل 03: ' + format_count(total + 3, 'أمر'),
        'أقل 04: ' + format_count(total + 4, 'تنبيه'),
        'الطي 05: ' + format_count(total + 5, 'دقيقة'),
        'المسح 06: ' + format_count(total + 6, 'مهمة'),
        'الطي 07: ' + format_count(total + 7, 'بطاقة'),
        'الاسترجاع 08: ' + format_count(total + 8, 'بطاقة'),
        'العرض 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'فشل', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'بانتظار المراجعة 00: ' + format_count(total + 0, 'مهمة'),
        'الحالة 01: ' + format_count(total + 1, 'رسالة'),
        'الإخفاء 02: ' + format_count(total + 2, 'رسالة'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'تنبيه'),
        'بانتظار المراجعة 04: ' + format_count(total + 4, 'بطاقة'),
        'التوسيع 05: ' + format_count(total + 5, 'بطاقة'),
        'الطي 06: ' + format_count(total + 6, 'سطر'),
        'التراجع 07: ' + format_count(total + 7, 'تنبيه'),
        'الفرز 08: ' + format_count(total + 8, 'ملف'),
        'بانتظار المراجعة 09: ' + format_count(total + 9, 'رسالة'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'الإجراء 00: ' + format_count(total + 0, 'تنبيه'),
        'الترتيب 01: ' + format_count(total + 1, 'رسالة'),
        'الحفظ 02: ' + format_count(total + 2, 'رسالة'),
        'أقل 03: ' + format_count(total + 3, 'تنبيه'),
        'التراجع 04: ' + format_count(total + 4, 'سطر'),
        'التأكيد 05: ' + format_count(total + 5, 'سطر'),
        'الإخفاء 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'التصفية 00: ' + format_count(total + 0, 'تنبيه'),
        'التصفية 01: ' + format_count(total + 1, 'أمر'),
        'المزيد 02: ' + format_count(total + 2, 'بطاقة'),
        'التراجع 03: ' + format_count(total + 3, 'سطر'),
        'الحالة 04: ' + format_count(total + 4, 'أمر'),
        'التأكيد 05: ' + format_count(total + 5, 'رسالة'),
        'المزيد 06: ' + format_count(total + 6, 'بطاقة'),
    ]
    return {'key': 'التصفية', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'الحفظ 00: ' + format_count(total + 0, 'دقيقة'),
        'المزيد 01: ' + format_count(total + 1, 'مهمة'),
        'الحفظ 02: ' + format_count(total + 2, 'دقيقة'),
        'المسح 03: ' + format_count(total + 3, 'أمر'),
        'المزيد 04: ' + format_count(total + 4, 'أمر'),
        'البحث 05: ' + format_count(total + 5, 'رسالة'),
        'المزيد 06: ' + format_count(total + 6, 'دقيقة'),
        'البحث 07: ' + format_count(total + 7, 'بطاقة'),
        'التأكيد 08: ' + format_count(total + 8, 'سطر'),
        'بانتظار المراجعة 09: ' + format_count(total + 9, 'بطاقة'),
    ]
    return {'key': 'المزيد', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'الملخص 00: ' + format_count(total + 0, 'أمر'),
        'التوسيع 01: ' + format_count(total + 1, 'سطر'),
        'الإجراء 02: ' + format_count(total + 2, 'تنبيه'),
        'الاسترجاع 03: ' + format_count(total + 3, 'سطر'),
        'الاسترجاع 04: ' + format_count(total + 4, 'أمر'),
    ]
    return {'key': 'الحالة', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'الاسترجاع 00: ' + format_count(total + 0, 'دقيقة'),
        'تم 01: ' + format_count(total + 1, 'دقيقة'),
        'الترتيب 02: ' + format_count(total + 2, 'ملف'),
        'بانتظار المراجعة 03: ' + format_count(total + 3, 'بطاقة'),
        'التصفية 04: ' + format_count(total + 4, 'بطاقة'),
        'المسح 05: ' + format_count(total + 5, 'دقيقة'),
        'التصفية 06: ' + format_count(total + 6, 'أمر'),
        'التصفية 07: ' + format_count(total + 7, 'سطر'),
        'الطي 08: ' + format_count(total + 8, 'ملف'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'العرض 00: ' + format_count(total + 0, 'تنبيه'),
        'المسح 01: ' + format_count(total + 1, 'رسالة'),
        'التصفية 02: ' + format_count(total + 2, 'رسالة'),
        'تم 03: ' + format_count(total + 3, 'بطاقة'),
        'البحث 04: ' + format_count(total + 4, 'رسالة'),
        'الإجراء 05: ' + format_count(total + 5, 'مهمة'),
        'أقل 06: ' + format_count(total + 6, 'تنبيه'),
        'الفرز 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'الاسترجاع', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'التأكيد 00: ' + format_count(total + 0, 'بطاقة'),
        'العرض 01: ' + format_count(total + 1, 'سطر'),
        'البحث 02: ' + format_count(total + 2, 'رسالة'),
        'التأكيد 03: ' + format_count(total + 3, 'رسالة'),
        'التوسيع 04: ' + format_count(total + 4, 'ملف'),
        'التحديث 05: ' + format_count(total + 5, 'بطاقة'),
        'التحديث 06: ' + format_count(total + 6, 'ملف'),
        'الاسترجاع 07: ' + format_count(total + 7, 'تنبيه'),
        'المزيد 08: ' + format_count(total + 8, 'دقيقة'),
        'جارٍ التنفيذ 09: ' + format_count(total + 9, 'أمر'),
    ]
    return {'key': 'الحفظ', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'التحديث 00: ' + format_count(total + 0, 'دقيقة'),
        'المسح 01: ' + format_count(total + 1, 'سطر'),
        'الملخص 02: ' + format_count(total + 2, 'أمر'),
        'المزيد 03: ' + format_count(total + 3, 'مهمة'),
        'التفاصيل 04: ' + format_count(total + 4, 'رسالة'),
        'البحث 05: ' + format_count(total + 5, 'ملف'),
        'الملخص 06: ' + format_count(total + 6, 'تنبيه'),
        'الحفظ 07: ' + format_count(total + 7, 'تنبيه'),
    ]
    return {'key': 'الإخفاء', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'الترتيب 00: ' + format_count(total + 0, 'بطاقة'),
        'الاسترجاع 01: ' + format_count(total + 1, 'سطر'),
        'البحث 02: ' + format_count(total + 2, 'دقيقة'),
        'التصفية 03: ' + format_count(total + 3, 'سطر'),
        'الفرز 04: ' + format_count(total + 4, 'سطر'),
    ]
    return {'key': 'العرض', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'التفاصيل 00: ' + format_count(total + 0, 'تنبيه'),
        'الترتيب 01: ' + format_count(total + 1, 'رسالة'),
        'أقل 02: ' + format_count(total + 2, 'دقيقة'),
        'المزيد 03: ' + format_count(total + 3, 'تنبيه'),
        'جارٍ التنفيذ 04: ' + format_count(total + 4, 'سطر'),
        'تم 05: ' + format_count(total + 5, 'أمر'),
    ]
    return {'key': 'جارٍ_التنفيذ', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'التوسيع 00: ' + format_count(total + 0, 'رسالة'),
        'المسح 01: ' + format_count(total + 1, 'أمر'),
        'الترتيب 02: ' + format_count(total + 2, 'ملف'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'ملف'),
    ]
    return {'key': 'الترتيب', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'التحديث 00: ' + format_count(total + 0, 'بطاقة'),
        'أقل 01: ' + format_count(total + 1, 'سطر'),
        'العرض 02: ' + format_count(total + 2, 'سطر'),
        'البحث 03: ' + format_count(total + 3, 'بطاقة'),
        'المزيد 04: ' + format_count(total + 4, 'سطر'),
        'العرض 05: ' + format_count(total + 5, 'ملف'),
        'بانتظار المراجعة 06: ' + format_count(total + 6, 'دقيقة'),
    ]
    return {'key': 'التفاصيل', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'الإجراء 00: ' + format_count(total + 0, 'سطر'),
        'الطي 01: ' + format_count(total + 1, 'ملف'),
        'الفرز 02: ' + format_count(total + 2, 'أمر'),
        'الحالة 03: ' + format_count(total + 3, 'أمر'),
        'الفرز 04: ' + format_count(total + 4, 'سطر'),
        'التراجع 05: ' + format_count(total + 5, 'أمر'),
        'الحالة 06: ' + format_count(total + 6, 'سطر'),
        'أقل 07: ' + format_count(total + 7, 'تنبيه'),
        'جارٍ التنفيذ 08: ' + format_count(total + 8, 'تنبيه'),
        'التحديث 09: ' + format_count(total + 9, 'سطر'),
    ]
    return {'key': 'تم', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'المزيد 00: ' + format_count(total + 0, 'مهمة'),
        'الطي 01: ' + format_count(total + 1, 'تنبيه'),
        'بانتظار المراجعة 02: ' + format_count(total + 2, 'مهمة'),
        'الإجراء 03: ' + format_count(total + 3, 'أمر'),
        'المسح 04: ' + format_count(total + 4, 'سطر'),
        'جارٍ التنفيذ 05: ' + format_count(total + 5, 'رسالة'),
        'جارٍ التنفيذ 06: ' + format_count(total + 6, 'رسالة'),
    ]
    return {'key': 'المسح', 'total': total, 'lines': lines, 'state': state_label(total)}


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
        'جارٍ التنفيذ 00: ' + format_count(total + 0, 'رسالة'),
        'تم 01: ' + format_count(total + 1, 'ملف'),
        'البحث 02: ' + format_count(total + 2, 'تنبيه'),
        'جارٍ التنفيذ 03: ' + format_count(total + 3, 'تنبيه'),
    ]
    return {'key': 'الفرز', 'total': total, 'lines': lines, 'state': state_label(total)}


__all__ = ['DEFAULTS', 'STATES', 'ACCENT_HEX', 'LABELS', 'WorkspacesFocusmode00Card', 'WorkspacesFocusmode01Card', 'WorkspacesFocusmode02Card', '_report_focusmode_001', '_report_focusmode_002', '_report_focusmode_003', '_report_focusmode_004', '_report_focusmode_005', '_report_focusmode_006', '_report_focusmode_007', '_report_focusmode_008', '_report_focusmode_009', '_report_focusmode_010', '_report_focusmode_011', '_report_focusmode_012', '_report_focusmode_013', '_report_focusmode_014', '_report_focusmode_015', '_report_focusmode_016', '_report_focusmode_017', '_report_focusmode_018', '_report_focusmode_019', '_report_focusmode_020', '_report_focusmode_021', '_report_focusmode_022', '_report_focusmode_023', '_report_focusmode_024', '_report_focusmode_025', '_report_focusmode_026', '_report_focusmode_027']
