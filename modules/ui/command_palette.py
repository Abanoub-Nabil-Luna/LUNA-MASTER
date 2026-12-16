# -*- coding: utf-8 -*-
"""
لوحة الأوامر السريعة (Ctrl+K) — كل أوامر LUNA الحقيقية في مكان واحد.

فلسفة التنفيذ (مهارات التصميم):
- مفتاح يُستخدم مئات المرات يوميًا => فتح وإغلاق فوريان بلا أي حركة.
- Operate mode: قابلية مسح سريعة، أقسام واضحة، تلميح اختصار لكل أمر.
- كل الألوان من tokens نظام التصميم عبر command_palette_qss — لا ألوان داخل الوحدة.
- بحث عربي متسامح (أ/إ/آ => ا، ة => ه، ى => ي) مع كلمات مفتاحية اختيارية.
"""
import re

try:
    from .accessibility import AccessibilityContract, apply_accessibility_contract
except ImportError:  # compatibility: legacy tests import this module from modules/ui directly
    from accessibility import AccessibilityContract, apply_accessibility_contract

_ARABIC_FOLD = str.maketrans({'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ة': 'ه', 'ى': 'ي'})
_ARABIC_MARKS = re.compile('[\u0640\u064B-\u0652\u0670]')

try:
    from PySide6.QtCore import QSize, Qt
    from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QLineEdit,
                                   QListWidget, QListWidgetItem, QVBoxLayout, QWidget)
    SECTION_ROLE = Qt.ItemDataRole.UserRole + 1
    COMMAND_ROLE = Qt.ItemDataRole.UserRole + 2
    QT_AVAILABLE = True
except ImportError:  # بيئات بلا مكتبات Qt (اختبارات headless) — الدوال النقية تبقى صالحة
    SECTION_ROLE = 257
    COMMAND_ROLE = 258
    QT_AVAILABLE = False


def normalize_query(text):
    """توحيد النص العربي/الإنجليزي للمقارنة: حالة أحرف + همزات وتاء مربوطة وتشكيل."""
    return _ARABIC_MARKS.sub('', (text or '').strip().lower().translate(_ARABIC_FOLD))


def filter_commands(commands, query):
    """فلترة أوامر اللوحة على الاستعلام؛ الإدخال الفارغ يعيد كل الأوامر بترتيبها."""
    needle = normalize_query(query)
    if not needle:
        return list(commands)
    tokens = needle.split()
    matched = []
    for command in commands:
        haystack = normalize_query(' '.join([
            command.get('label', ''),
            command.get('section', ''),
            command.get('keywords', ''),
            command.get('hint', ''),
        ]))
        if all(token in haystack for token in tokens):
            matched.append(command)
    return matched


if QT_AVAILABLE:

    class CommandPalette(QDialog):
        """حوار عائم بلا إطار: بحث، أسهم، Enter للتنفيذ، Esc للإغلاق — فوري بلا حركة."""

        def __init__(self, parent, commands, style_provider):
            super().__init__(parent)
            self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
            self.setModal(True)
            self.setObjectName('commandPalette')
            self._all_commands = list(commands)
            self._style_provider = style_provider
            self._rows = []
            self._last_section = None

            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)

            self.input = QLineEdit(self)
            self.input.setObjectName('commandPaletteInput')
            self.input.setPlaceholderText('ابحث عن أمر أو صفحة…  (Esc للإغلاق)')
            self.input.setClearButtonEnabled(True)
            apply_accessibility_contract(self.input, AccessibilityContract(
                name="البحث عن أمر", description="اكتب اسم صفحة أو أمر للتنقل السريع",
                tooltip="اكتب للبحث، واستخدم السهمين للتنقل وEnter للتنفيذ",
                role="search",
            ))
            self.input.textChanged.connect(self._refresh)
            self.input.installEventFilter(self)
            layout.addWidget(self.input)

            self.list = QListWidget(self)
            self.list.setObjectName('commandPaletteList')
            self.list.setUniformItemSizes(False)
            self.list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
            self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            apply_accessibility_contract(self.list, AccessibilityContract(
                name="نتائج لوحة الأوامر",
                description="قائمة الأوامر المطابقة؛ استخدم الأسهم ثم Enter للتنفيذ",
                role="list",
            ))
            self.list.itemActivated.connect(self._activate_item)
            self.list.itemClicked.connect(self._activate_item)
            layout.addWidget(self.list, 1)

            self.setFixedSize(560, 420)

        # ---------- واجهة عامة ----------

        def show_palette(self):
            """فتح فوري: إعادة تنسيق من مصدر الثيم الحالي، تفريغ البحث، تحديد أول نتيجة."""
            self.setStyleSheet(self._style_provider())
            self.input.blockSignals(True)
            self.input.clear()
            self.input.blockSignals(False)
            self._refresh('')
            self._move_near_parent_top()
            self.show()
            self.raise_()
            self.activateWindow()
            self.input.setFocus()

        def update_commands(self, commands):
            self._all_commands = list(commands)

        # ---------- بناء الصفوف ----------

        def _refresh(self, query):
            self.list.clear()
            self._rows = []
            self._last_section = None
            for command in filter_commands(self._all_commands, query):
                self._append_section_header(command.get('section', ''))
                self._append_command_row(command)
            if not self._rows:
                item = QListWidgetItem(self.list)
                item.setFlags(Qt.ItemFlag.NoItemFlags)
                item.setSizeHint(QSize(0, 56))
                empty = QLabel('لا توجد نتائج مطابقة — جرّب كلمة أخرى.')
                empty.setObjectName('commandPaletteEmpty')
                apply_accessibility_contract(empty, AccessibilityContract(
                    name="لا توجد نتائج", description="غيّر عبارة البحث لعرض أوامر أخرى",
                    role="status", focusable=False,
                ))
                self.list.setItemWidget(item, empty)
                self.list.addItem(item)
                return
            self.list.setCurrentRow(0)

        def _append_section_header(self, section):
            if not section or self._last_section == section:
                return
            self._last_section = section
            item = QListWidgetItem(self.list)
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            item.setData(SECTION_ROLE, section)
            item.setSizeHint(QSize(0, 30))
            header = QLabel(section)
            header.setObjectName('commandSectionLabel')
            apply_accessibility_contract(header, AccessibilityContract(
                name="قسم " + str(section)[:120], role="heading", focusable=False,
            ))
            self.list.setItemWidget(item, header)
            self.list.addItem(item)

        def _append_command_row(self, command):
            item = QListWidgetItem(self.list)
            item.setSizeHint(QSize(0, 36))
            row = QWidget()
            row.setObjectName('commandRow')
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(16, 0, 16, 0)
            row_layout.setSpacing(10)
            command_label = str(command.get('label', '') or '').strip()[:160]
            command_hint = str(command.get('hint', '') or '').strip()[:120]
            command_description = str(command.get('description') or command_hint or "تنفيذ هذا الأمر")[:500]
            item.setText(command_label)
            apply_accessibility_contract(row, AccessibilityContract(
                name=command_label or "أمر بدون اسم",
                description=command_description,
                tooltip=command_hint,
                role="command",
                focusable=False,
            ))
            label = QLabel(command_label)
            label.setObjectName('commandRowLabel')
            apply_accessibility_contract(label, AccessibilityContract(
                name=command_label or "أمر بدون اسم", role="label", focusable=False,
            ))
            row_layout.addWidget(label)
            row_layout.addStretch(1)
            if command_hint:
                hint = QLabel(command_hint)
                hint.setObjectName('commandRowHint')
                apply_accessibility_contract(hint, AccessibilityContract(
                    name="اختصار الأمر", description=command_hint, role="hint", focusable=False,
                ))
                row_layout.addWidget(hint)
            self.list.setItemWidget(item, row)
            item.setData(COMMAND_ROLE, len(self._rows))
            self.list.addItem(item)
            self._rows.append(command)

        # ---------- تفاعل ----------

        def eventFilter(self, source, event):
            if source is self.input and event.type() == event.Type.KeyPress:
                key = event.key()
                if key in (Qt.Key.Key_Down, Qt.Key.Key_Up):
                    count = self.list.count()
                    if count:
                        row = max(0, self.list.currentRow())
                        step = 1 if key == Qt.Key.Key_Down else -1
                        for _ in range(count):
                            row = (row + step) % count
                            candidate = self.list.item(row)
                            if candidate and candidate.flags() & Qt.ItemFlag.ItemIsSelectable:
                                self.list.setCurrentRow(row)
                                break
                    return True
                if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                    self._activate_item(self.list.currentItem())
                    return True
            return super().eventFilter(source, event)

        def _activate_item(self, item):
            if item is None:
                return
            index = item.data(COMMAND_ROLE)
            if index is None:
                return
            command = self._rows[index]
            self.done(QDialog.DialogCode.Accepted)
            command['run']()

        def keyPressEvent(self, event):
            if event.key() == Qt.Key.Key_Escape:
                self.done(QDialog.DialogCode.Rejected)
                return
            super().keyPressEvent(event)

        def _move_near_parent_top(self):
            parent = self.parent()
            if parent is None:
                return
            geometry = parent.geometry()
            x = geometry.x() + (geometry.width() - self.width()) // 2
            y = geometry.y() + max(72, int(geometry.height() * 0.12))
            self.move(x, y)
