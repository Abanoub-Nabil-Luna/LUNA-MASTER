"""First-class Projects workspace page built on the existing ProjectWorkspaceStore."""
from __future__ import annotations
from pathlib import Path
from urllib.parse import urlsplit

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QStackedWidget,
    QVBoxLayout, QWidget,
)

from . import line_icons
from .accessibility import AccessibilityContract, apply_accessibility_contract
from .form_validation import FieldRule, FormSchema, FormState, bind_combo_field, bind_text_field
from .projects_model import (
    FILTERS, FILTER_LABELS_AR, STATUS_LABELS_AR, card_model,
    filter_projects, grid_columns, parse_tags,
)


def _validate_project_link(value):
    try:
        parsed = urlsplit(str(value).strip())
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            return "أدخل رابطًا كاملًا يبدأ بـ http:// أو https://."
        if parsed.username or parsed.password:
            return "لا تضع بيانات تسجيل الدخول داخل الرابط."
        _ = parsed.port  # يرفض المنافذ غير الرقمية أو الخارجة عن النطاق.
        if any(char.isspace() for char in str(value)):
            return "الرابط لا يمكن أن يحتوي على مسافات."
        return None
    except Exception:
        return "صيغة الرابط غير صالحة."


class _NewProjectDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("projectDialog")
        self.setWindowTitle("مشروع جديد")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setMinimumWidth(440)
        form = QFormLayout(self)
        self.name = QLineEdit()
        self.name.setPlaceholderText("اسم المشروع")
        apply_accessibility_contract(self.name, AccessibilityContract(
            name="اسم المشروع", description="اكتب اسمًا واضحًا للمشروع", role="input"
        ))
        self.description = QPlainTextEdit()
        self.description.setFixedHeight(76)
        self.description.setPlaceholderText("وصف قصير (اختياري)")
        apply_accessibility_contract(self.description, AccessibilityContract(
            name="وصف المشروع", description="وصف اختياري مختصر للمشروع", role="input"
        ))
        self.tags = QLineEdit()
        self.tags.setPlaceholderText("وسوم مفصولة بفاصلة")
        apply_accessibility_contract(self.tags, AccessibilityContract(
            name="وسوم المشروع", description="أدخل الوسوم وافصل بينها بفواصل", role="input"
        ))
        self.error = QLabel("")
        apply_accessibility_contract(self.error, AccessibilityContract(
            name="رسالة التحقق من بيانات المشروع",
            description="تظهر هنا الأخطاء التي تحتاج إلى تصحيح قبل إنشاء المشروع",
            role="status",
            focusable=False,
        ))
        self._form_state = FormState(FormSchema({
            "name": FieldRule(required=True, min_length=1, max_length=120, label="اسم المشروع"),
            "description": FieldRule(max_length=500, label="وصف المشروع"),
            "tags": FieldRule(max_length=500, label="وسوم المشروع"),
        }))
        bind_text_field(self.name, self._form_state, "name")
        bind_text_field(self.description, self._form_state, "description")
        bind_text_field(self.tags, self._form_state, "tags")
        self.error.setObjectName("projectError")
        form.addRow("الاسم", self.name)
        form.addRow("الوصف", self.description)
        form.addRow("الوسوم", self.tags)
        form.addRow(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("إنشاء")
        buttons.button(QDialogButtonBox.Cancel).setText("إلغاء")
        apply_accessibility_contract(buttons.button(QDialogButtonBox.Ok), AccessibilityContract(
            name="إنشاء المشروع", description="إنشاء المشروع بالبيانات المدخلة", role="action"
        ))
        apply_accessibility_contract(buttons.button(QDialogButtonBox.Cancel), AccessibilityContract(
            name="إلغاء إنشاء المشروع", description="إغلاق النافذة دون إنشاء مشروع", role="action"
        ))
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def _accept(self):
        self._form_state.update("name", self.name.text())
        self._form_state.update("description", self.description.toPlainText())
        self._form_state.update("tags", self.tags.text())
        issues = self._form_state.validate_all()
        if issues:
            issue = issues[0]
            self.error.setText(issue.message)
            self.error.setAccessibleDescription(issue.message)
            field = {
                "name": self.name,
                "description": self.description,
                "tags": self.tags,
            }.get(issue.field, self.name)
            field.setFocus()
            return
        self.error.clear()
        self.accept()

    def values(self):
        normalized = self._form_state.values(normalized=True)
        return {
            "name": normalized["name"],
            "description": normalized["description"],
            "tags": parse_tags(normalized["tags"]),
        }


class _ProjectCard(QFrame):
    opened = Signal(str)

    def __init__(self, model, parent=None):
        super().__init__(parent)
        self.setObjectName("projectCard")
        self.setProperty("status", model["status"])
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(150)
        self.setAccessibleName("فتح المشروع " + model["name"])
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)
        head = QHBoxLayout()
        mark = QLabel(model["initial"])
        mark.setObjectName("projectBadge")
        mark.setFixedSize(36, 36)
        mark.setAlignment(Qt.AlignCenter)
        title = QLabel(model["name"])
        title.setObjectName("projectTitle")
        title.setProperty("veioI18nSkip", True)
        title.setWordWrap(True)
        status = QLabel(model["status_label"])
        status.setObjectName("projectStatus")
        status.setProperty("status", model["status"])
        head.addWidget(mark)
        head.addWidget(title, 1)
        head.addWidget(status)
        layout.addLayout(head)
        desc = QLabel(model["description"] or "لا يوجد وصف")
        desc.setObjectName("projectDescription")
        if model["description"]:
            desc.setProperty("veioI18nSkip", True)
        desc.setWordWrap(True)
        desc.setAlignment(Qt.AlignTop | Qt.AlignLeading)
        layout.addWidget(desc, 1)
        if model["tags"]:
            tags = QLabel("  ·  ".join("#" + tag for tag in model["tags"]))
            tags.setObjectName("projectTags")
            layout.addWidget(tags)
        foot = QHBoxLayout()
        facts = QLabel("   ".join(model["facts"]))
        facts.setObjectName("projectFacts")
        updated = QLabel(model["updated"])
        updated.setObjectName("projectUpdated")
        foot.addWidget(facts)
        foot.addStretch(1)
        foot.addWidget(updated)
        layout.addLayout(foot)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.rect().contains(event.position().toPoint()):
            self.opened.emit(str(self.property("projectId") or ""))
        super().mouseReleaseEvent(event)


class ProjectsWorkspacePage(QWidget):
    """Projects list and detail editor. Every mutation requires a caller-owned approval."""

    def __init__(self, store, *, authorize, rtl=lambda: True, icon_color=lambda: "#c3c8ee",
                 notify=None, after_change=None, on_deleted=None, parent=None):
        super().__init__(parent)
        self.setObjectName("projectsPage")
        self._store = store
        self._authorize = authorize or (lambda _description: False)
        self._rtl = rtl
        self._icon_color = icon_color
        self._notify = notify or (lambda _message: None)
        self._after_change = after_change or (lambda: None)
        self._on_deleted = on_deleted
        self._filter = "all"
        self._current_id = None
        self._columns = 0
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        self.stack = QStackedWidget(self)
        root.addWidget(self.stack)
        self.stack.addWidget(self._build_list())
        self.stack.addWidget(self._build_detail())
        self.refresh()

    def _allowed(self, description):
        try:
            return bool(self._authorize(str(description)))
        except Exception as error:
            self._notify("تعذّر التحقق من الصلاحية: " + type(error).__name__)
            return False

    def _projects(self):
        if self._store is None:
            return []
        try:
            return self._store.list_projects(include_archived=True)
        except Exception as error:
            self._notify("تعذّرت قراءة المشاريع: " + type(error).__name__)
            return []

    def _build_list(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        head = QHBoxLayout()
        titles = QVBoxLayout()
        title = QLabel("المشاريع")
        title.setObjectName("projectsTitle")
        self.subtitle = QLabel("")
        self.subtitle.setObjectName("projectsSubtitle")
        titles.addWidget(title)
        titles.addWidget(self.subtitle)
        head.addLayout(titles)
        head.addStretch(1)
        self.search = QLineEdit()
        self.search.setObjectName("projectsSearch")
        self.search.setPlaceholderText("ابحث بالاسم أو الوصف أو الوسم…")
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumWidth(190)
        self.search.setMaximumWidth(330)
        apply_accessibility_contract(self.search, AccessibilityContract(
            name="البحث في المشاريع", description="ابحث باسم المشروع أو وصفه أو وسومه",
            tooltip="البحث في المشاريع", role="search",
        ))
        self.search.textChanged.connect(lambda _text: self._rebuild_cards())
        self.new_button = QPushButton("  مشروع جديد")
        self.new_button.setObjectName("projectsNew")
        self.new_button.setCursor(Qt.PointingHandCursor)
        apply_accessibility_contract(self.new_button, AccessibilityContract(
            name="مشروع جديد", description="إنشاء مساحة مشروع جديدة", role="action"
        ))
        self.new_button.clicked.connect(self._create)
        head.addWidget(self.search)
        head.addWidget(self.new_button)
        layout.addLayout(head)

        filters = QHBoxLayout()
        filters.setSpacing(7)
        self._chips = {}
        for key in FILTERS:
            chip = QPushButton(FILTER_LABELS_AR[key])
            chip.setObjectName("projectsChip")
            chip.setCheckable(True)
            chip.setCursor(Qt.PointingHandCursor)
            apply_accessibility_contract(chip, AccessibilityContract(
                name="تصفية المشاريع: " + FILTER_LABELS_AR[key],
                description="عرض المشاريع حسب الحالة المحددة", role="filter",
            ))
            chip.clicked.connect(lambda _checked=False, value=key: self._set_filter(value))
            filters.addWidget(chip)
            self._chips[key] = chip
        filters.addStretch(1)
        layout.addLayout(filters)
        self._chips["all"].setChecked(True)

        self.empty = QLabel("")
        self.empty.setObjectName("projectsEmpty")
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setWordWrap(True)
        self.empty.hide()
        layout.addWidget(self.empty)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("projectsScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.grid_host = QWidget()
        self.grid_host.setObjectName("projectsGrid")
        self.grid = QGridLayout(self.grid_host)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(14)
        self.grid.setVerticalSpacing(14)
        self.scroll.setWidget(self.grid_host)
        layout.addWidget(self.scroll, 1)
        line_icons.apply_icon(self.new_button, "plus", self._icon_color(), 17)
        return page

    def _build_detail(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)
        bar = QHBoxLayout()
        self.back_button = QPushButton("  المشاريع")
        self.back_button.setObjectName("projectsBack")
        self.back_button.setCursor(Qt.PointingHandCursor)
        apply_accessibility_contract(self.back_button, AccessibilityContract(
            name="العودة إلى المشاريع", description="الرجوع إلى قائمة المشاريع", role="navigation"
        ))
        self.back_button.clicked.connect(self.show_list)
        line_icons.apply_icon(self.back_button, "projects", self._icon_color(), 17)
        self.detail_title = QLabel("")
        self.detail_title.setObjectName("projectsTitle")
        self.detail_title.setProperty("veioI18nSkip", True)
        self.delete_button = QPushButton("حذف المشروع")
        self.delete_button.setObjectName("projectsDanger")
        apply_accessibility_contract(self.delete_button, AccessibilityContract(
            name="حذف المشروع", description="حذف المشروع بعد تأكيد العملية", role="destructive_action"
        ))
        self.delete_button.clicked.connect(self._delete)
        self.save_button = QPushButton("حفظ التعديلات")
        self.save_button.setObjectName("projectsNew")
        apply_accessibility_contract(self.save_button, AccessibilityContract(
            name="حفظ تعديلات المشروع", description="حفظ بيانات المشروع الحالية", role="action"
        ))
        self.save_button.clicked.connect(self._save)
        bar.addWidget(self.back_button)
        bar.addWidget(self.detail_title, 1)
        bar.addWidget(self.delete_button)
        bar.addWidget(self.save_button)
        outer.addLayout(bar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        body = QWidget()
        body.setObjectName("projectDetailBody")
        form = QVBoxLayout(body)
        form.setContentsMargins(0, 0, 4, 0)
        form.setSpacing(12)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)

        def panel(heading):
            frame = QFrame()
            frame.setObjectName("projectPanel")
            column = QVBoxLayout(frame)
            column.setContentsMargins(16, 14, 16, 14)
            column.setSpacing(8)
            label = QLabel(heading)
            label.setObjectName("projectPanelTitle")
            column.addWidget(label)
            form.addWidget(frame)
            return column

        basics = panel("الأساسيات")
        self.f_name = QLineEdit()
        self.f_name.setPlaceholderText("اسم المشروع")
        apply_accessibility_contract(self.f_name, AccessibilityContract(
            name="اسم المشروع", description="تعديل اسم المشروع", role="input"
        ))
        self.f_description = QPlainTextEdit()
        self.f_description.setFixedHeight(82)
        self.f_description.setPlaceholderText("وصف المشروع")
        apply_accessibility_contract(self.f_description, AccessibilityContract(
            name="وصف المشروع", description="تعديل وصف المشروع", role="input"
        ))
        row = QHBoxLayout()
        self.f_tags = QLineEdit()
        self.f_tags.setPlaceholderText("وسوم مفصولة بفاصلة")
        apply_accessibility_contract(self.f_tags, AccessibilityContract(
            name="وسوم المشروع", description="تعديل وسوم المشروع", role="input"
        ))
        self.f_status = QComboBox()
        apply_accessibility_contract(self.f_status, AccessibilityContract(
            name="حالة المشروع", description="اختيار حالة المشروع", role="selector"
        ))
        for key in ("active", "paused", "archived"):
            self.f_status.addItem(STATUS_LABELS_AR[key], key)
        row.addWidget(self.f_tags, 1)
        row.addWidget(self.f_status)
        basics.addWidget(self.f_name)
        basics.addWidget(self.f_description)
        basics.addLayout(row)

        instructions = panel("تعليمات المشروع")
        note = QLabel("تُحفظ كنص مرجعي لهذا المشروع، ولا تُنفَّذ تلقائيًا.")
        note.setObjectName("projectsSubtitle")
        self.f_instructions = QPlainTextEdit()
        self.f_instructions.setMinimumHeight(130)
        apply_accessibility_contract(self.f_instructions, AccessibilityContract(
            name="تعليمات المشروع", description="نص مرجعي يوضح سياق المشروع وتعليماته", role="input"
        ))
        instructions.addWidget(note)
        instructions.addWidget(self.f_instructions)

        files = panel("الملفات")
        self.f_files = QListWidget()
        self.f_files.setMinimumHeight(100)
        file_row = QHBoxLayout()
        add_file = QPushButton("إضافة ملفات")
        add_file.setObjectName("projectsChip")
        apply_accessibility_contract(add_file, AccessibilityContract(
            name="إضافة ملفات للمشروع", description="اختيار ملفات لإرفاقها بالمشروع", role="action"
        ))
        remove_file = QPushButton("إزالة المحدد")
        remove_file.setObjectName("projectsChip")
        apply_accessibility_contract(remove_file, AccessibilityContract(
            name="إزالة الملف المحدد", description="إزالة المرفق المحدد من المشروع", role="destructive_action"
        ))
        apply_accessibility_contract(self.f_files, AccessibilityContract(
            name="ملفات المشروع", description="قائمة الملفات المرتبطة بالمشروع", role="list"
        ))
        add_file.clicked.connect(self._add_files)
        remove_file.clicked.connect(self._remove_file)
        file_row.addWidget(add_file)
        file_row.addWidget(remove_file)
        file_row.addStretch(1)
        files.addWidget(self.f_files)
        files.addLayout(file_row)

        links = panel("الروابط")
        self.f_links = QListWidget()
        self.f_links.setMinimumHeight(86)
        link_row = QHBoxLayout()
        self.f_link = QLineEdit()
        self.f_link.setPlaceholderText("https://…")
        apply_accessibility_contract(self.f_link, AccessibilityContract(
            name="رابط المشروع", description="أدخل رابطًا لإضافته إلى المشروع", role="input"
        ))
        add_link = QPushButton("إضافة رابط")
        add_link.setObjectName("projectsChip")
        apply_accessibility_contract(add_link, AccessibilityContract(
            name="إضافة رابط للمشروع", description="إضافة الرابط المدخل إلى المشروع", role="action"
        ))
        apply_accessibility_contract(self.f_links, AccessibilityContract(
            name="روابط المشروع", description="قائمة الروابط المرتبطة بالمشروع", role="list"
        ))
        add_link.clicked.connect(self._add_link)
        link_row.addWidget(self.f_link, 1)
        link_row.addWidget(add_link)
        links.addWidget(self.f_links)
        links.addLayout(link_row)

        self._detail_form_state = FormState(FormSchema({
            "name": FieldRule(required=True, min_length=1, max_length=120, label="اسم المشروع"),
            "description": FieldRule(max_length=500, label="وصف المشروع"),
            "instructions": FieldRule(max_length=4000, label="تعليمات المشروع"),
            "tags": FieldRule(max_length=500, label="وسوم المشروع"),
            "status": FieldRule(required=True, choices=("active", "paused", "archived"), label="حالة المشروع"),
        }))
        self._link_state = FormState(FormSchema({
            "link": FieldRule(max_length=2048, validator=_validate_project_link, label="رابط المشروع"),
        }))
        self._detail_bindings = [
            bind_text_field(self.f_name, self._detail_form_state, "name"),
            bind_text_field(self.f_description, self._detail_form_state, "description"),
            bind_text_field(self.f_instructions, self._detail_form_state, "instructions"),
            bind_text_field(self.f_tags, self._detail_form_state, "tags"),
            bind_combo_field(self.f_status, self._detail_form_state, "status"),
        ]
        self._link_binding = bind_text_field(self.f_link, self._link_state, "link")
        form.addStretch(1)
        return page

    def refresh(self):
        if self._store is None:
            self.new_button.setEnabled(False)
            self.scroll.hide()
            self.empty.setText("مساحات المشاريع غير متاحة حاليًا؛ تعذّر تهيئة التخزين المحلي.")
            self.empty.show()
            return
        self._rebuild_cards()

    def _set_filter(self, key):
        self._filter = key
        for name, button in self._chips.items():
            button.setChecked(name == key)
        self._rebuild_cards()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "scroll") and self.stack.currentIndex() == 0:
            columns = grid_columns(self.scroll.viewport().width())
            if columns != self._columns:
                self._rebuild_cards()

    def _rebuild_cards(self):
        if self._store is None:
            return
        rows = filter_projects(self._projects(), self.search.text(), self._filter)
        while self.grid.count():
            item = self.grid.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
        self._columns = grid_columns(self.scroll.viewport().width())
        for index, project in enumerate(rows):
            model = card_model(project, bool(self._rtl()))
            card = _ProjectCard(model, self.grid_host)
            card.setProperty("projectId", model["id"])
            card.opened.connect(self.open_project)
            # Hover treatment is stylesheet-driven so theme switches are immediate.
            self.grid.addWidget(card, index // self._columns, index % self._columns)
        total = len(self._projects())
        self.subtitle.setText(f"{total} مشروع".translate(str.maketrans("0123456789","٠١٢٣٤٥٦٧٨٩")))
        if rows:
            self.empty.hide()
            self.scroll.show()
        else:
            self.scroll.hide()
            self.empty.show()
            self.empty.setText(
                "لا توجد مشاريع بعد. أنشئ مشروعًا لتجمع تعليماتك وملفاتك وروابطك في مكان واحد."
                if total == 0 else "لا توجد نتائج مطابقة للبحث أو الفلتر الحالي."
            )

    def _create(self):
        if self._store is None:
            return
        dialog = _NewProjectDialog(self)
        if dialog.exec() != QDialog.Accepted:
            return
        data = dialog.values()
        if not self._allowed("إنشاء مشروع محلي باسم " + data["name"]):
            return
        try:
            project = self._store.create_project(
                data["name"], description=data["description"], tags=data["tags"]
            )
        except Exception as error:
            QMessageBox.warning(self, "مشروع جديد", f"تعذّر إنشاء المشروع:\n{error}")
            return
        self._changed("تم إنشاء المشروع")
        self.open_project(project["id"])

    def open_project(self, project_id):
        if self._store is None:
            return
        try:
            project = self._store.get_project(project_id, mark_opened=False)
        except Exception as error:
            self._notify("تعذّر فتح المشروع: " + str(error))
            return
        self._current_id = str(project_id)
        self._fill(project)
        self.stack.setCurrentIndex(1)

    def show_list(self):
        self._current_id = None
        self.stack.setCurrentIndex(0)
        self._rebuild_cards()

    def _fill(self, project):
        self.detail_title.setText(str(project.get("name", "")))
        self.f_name.setText(str(project.get("name", "")))
        self.f_description.setPlainText(str(project.get("description", "")))
        self.f_tags.setText("، ".join(project.get("tags") or ()))
        self.f_instructions.setPlainText(str(project.get("instructions", "")))
        selected = self.f_status.findData(project.get("status", "active"))
        self.f_status.setCurrentIndex(max(0, selected))
        self.f_files.clear()
        for row in project.get("attachments") or ():
            item = QListWidgetItem(str(row.get("filename", "")))
            item.setData(Qt.UserRole, row.get("filename"))
            self.f_files.addItem(item)
        self.f_links.clear()
        for row in project.get("links") or ():
            label = row.get("label") or ""
            url = str(row.get("url", ""))
            self.f_links.addItem(f"{label} — {url}" if label else url)
        self.f_link.clear()
        self._detail_form_state.reset({
            "name": self.f_name.text(),
            "description": self.f_description.toPlainText(),
            "instructions": self.f_instructions.toPlainText(),
            "tags": self.f_tags.text(),
            "status": self.f_status.currentData(),
        })
        self._link_state.reset({"link": ""})
        for binding in self._detail_bindings:
            binding.refresh(())
        self._link_binding.refresh(())

    def _current_name(self):
        return self.f_name.text().strip() or self._current_id or ""

    def _save(self):
        if not self._current_id:
            return
        self._detail_form_state.update("name", self.f_name.text())
        self._detail_form_state.update("description", self.f_description.toPlainText())
        self._detail_form_state.update("instructions", self.f_instructions.toPlainText())
        self._detail_form_state.update("tags", self.f_tags.text())
        self._detail_form_state.update("status", self.f_status.currentData())
        issues = self._detail_form_state.validate_all()
        if issues:
            issue = issues[0]
            QMessageBox.information(self, "حفظ المشروع", issue.message)
            field = {
                "name": self.f_name,
                "description": self.f_description,
                "instructions": self.f_instructions,
                "tags": self.f_tags,
                "status": self.f_status,
            }.get(issue.field, self.f_name)
            field.setFocus()
            return
        if not self._allowed("حفظ تعديلات المشروع " + self._current_name()):
            return
        values = self._detail_form_state.values(normalized=True)
        try:
            project = self._store.update_project(
                self._current_id,
                name=values["name"],
                description=values["description"],
                instructions=values["instructions"],
                tags=parse_tags(values["tags"]),
                status=values["status"],
            )
        except Exception as error:
            QMessageBox.warning(self, "حفظ المشروع", f"تعذّر الحفظ:\n{error}")
            return
        self._fill(project)
        self._changed("تم حفظ المشروع")

    def _add_files(self):
        if not self._current_id:
            return
        paths, _ = QFileDialog.getOpenFileNames(self, "اختر ملفات للمشروع")
        if not paths:
            return
        if not self._allowed(f"إضافة {len(paths)} ملف/ملفات إلى المشروع {self._current_name()}"):
            return
        failed = []
        for path in paths:
            try:
                self._store.add_attachment(self._current_id, path)
            except Exception as error:
                failed.append(f"{Path(path).name}: {error}")
        self._fill(self._store.get_project(self._current_id))
        self._changed("تم تحديث مرفقات المشروع")
        if failed:
            QMessageBox.warning(self, "إضافة ملفات", "تعذّرت إضافة بعض الملفات:\n" + "\n".join(failed))

    def _remove_file(self):
        item = self.f_files.currentItem()
        if item is None or not self._current_id:
            return
        filename = str(item.data(Qt.UserRole))
        if not self._allowed(f"إزالة المرفق {filename} من المشروع {self._current_name()}"):
            return
        try:
            self._fill(self._store.remove_attachment(self._current_id, filename))
        except Exception as error:
            QMessageBox.warning(self, "إزالة ملف", str(error))
            return
        self._changed("تمت إزالة الملف")

    def _add_link(self):
        if not self._current_id:
            return
        self._link_state.update("link", self.f_link.text())
        issues = self._link_state.validate_field("link")
        if issues:
            QMessageBox.information(self, "إضافة رابط", issues[0].message)
            self.f_link.setFocus()
            return
        url = str(self._link_state.values(normalized=True)["link"] or "").strip()
        if not url:
            return
        if not self._allowed("إضافة رابط إلى المشروع " + self._current_name()):
            return
        try:
            self._fill(self._store.add_link(self._current_id, url))
            self.f_link.clear()
        except Exception as error:
            QMessageBox.warning(self, "إضافة رابط", f"الرابط غير صالح أو تعذرت إضافته:\n{error}")
            return
        self._changed("تمت إضافة الرابط")

    def _delete(self):
        if not self._current_id:
            return
        name = self._current_name()
        answer = QMessageBox.question(
            self, "حذف المشروع",
            f"سيُحذف «{name}» نهائيًا مع كل مرفقاته. لا يمكن التراجع عن ذلك.\nهل تريد المتابعة؟",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        if not self._allowed("حذف المشروع " + name + " نهائيًا ومرفقاته"):
            return
        deleted_id = self._current_id
        try:
            self._store.delete_project(deleted_id, confirm=True)
        except Exception as error:
            QMessageBox.warning(self, "حذف المشروع", f"لم يُحذف المشروع:\n{error}")
            return
        if self._on_deleted is not None:
            try:
                self._on_deleted(deleted_id)
            except Exception as error:
                self._notify("تم حذف المشروع لكن تعذر تحديث المحادثات المرتبطة: " + type(error).__name__)
        self._changed("تم حذف المشروع")
        self.show_list()

    def _changed(self, message):
        try:
            self._after_change()
        except Exception:
            pass
        try:
            self._notify(message)
        except Exception:
            pass
        self._rebuild_cards()


__all__ = ["ProjectsWorkspacePage"]
