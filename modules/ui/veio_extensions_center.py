# -*- coding: utf-8 -*-
"""VEIO Extensions Center — UI for skill installs and MCP configuration."""
from __future__ import annotations

from PySide6.QtCore import Qt, QThread, Signal, Slot, QObject
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QTabWidget, QWidget, QListWidget, QListWidgetItem, QTextEdit,
    QFormLayout, QMessageBox, QGroupBox, QComboBox, QCheckBox,
)


_ACTIVE_EXTENSION_WORKERS = set()


class _PreviewBridge(QObject):
    """Deliver background-worker results on the dialog's GUI thread."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ready_callback = None
        self.failed_callback = None
        self.closed = False

    @Slot(object)
    def deliver_preview(self, preview):
        if not self.closed and callable(self.ready_callback):
            self.ready_callback(preview)

    @Slot(str)
    def deliver_failure(self, message):
        if not self.closed and callable(self.failed_callback):
            self.failed_callback(message)


class _SkillPreviewWorker(QThread):
    preview_ready = Signal(object)
    failed = Signal(str)

    def __init__(self, manager, source_url: str, parent=None):
        super().__init__(parent)
        self.manager = manager
        self.source_url = source_url

    def run(self):
        try:
            result = self.manager.preview_skill_from_github(self.source_url)
            self.preview_ready.emit(result)
        except Exception as exc:
            self.failed.emit(str(exc)[:1200])


class _ExtensionOperationWorker(QThread):
    result_ready = Signal(object)
    failed = Signal(str)

    def __init__(self, manager, operation: str, args=(), parent=None):
        super().__init__(parent)
        self.manager = manager
        self.operation = operation
        self.args = tuple(args)

    def run(self):
        try:
            method = getattr(self.manager, self.operation)
            self.result_ready.emit(method(*self.args))
        except Exception as exc:
            self.failed.emit(str(exc)[:1400])


def open_extensions_dialog(parent, manager):
    """Open the user-facing manager; no remote connection is made just by opening it."""
    if manager is None:
        QMessageBox.warning(parent, "مركز الإضافات", "مدير الإضافات غير متاح في هذه النسخة.")
        return

    dialog = QDialog(parent)
    dialog.setWindowTitle("مركز الإضافات والمكونات — VEIO")
    dialog.resize(820, 760)
    dialog.setLayoutDirection(Qt.RightToLeft)
    outer = QVBoxLayout(dialog)

    heading = QLabel("وسّع قدرات LUNA من غير تعديل البرنامج الأساسي")
    heading.setObjectName("pageTitle")
    outer.addWidget(heading)
    intro = QLabel(
        "يدير هذا المركز مهارات Agent Skills وخوادم MCP. المهارات تعليمات غير موثوقة ولا تشغّل "
        "سكريبتاتها. إضافة خادم MCP لا تتصل به تلقائيًا؛ كل عملية تظل خاضعة لموافقة VEIO."
    )
    intro.setWordWrap(True)
    intro.setObjectName("workspaceCardHint")
    outer.addWidget(intro)

    tabs = QTabWidget()
    outer.addWidget(tabs, 1)

    # ------------------------------ Agent Skills
    skills_page = QWidget()
    skills_layout = QVBoxLayout(skills_page)
    source_group = QGroupBox("إضافة مهارة من GitHub")
    source_layout = QVBoxLayout(source_group)
    source_input = QLineEdit()
    source_input.setPlaceholderText("https://github.com/owner/repo/tree/main/skills/skill-name")
    source_layout.addWidget(source_input)
    source_row = QHBoxLayout()
    preview_button = QPushButton("فحص المصدر ومعاينته")
    preview_button.setCursor(Qt.PointingHandCursor)
    source_row.addWidget(preview_button)
    source_row.addStretch()
    source_layout.addLayout(source_row)
    skills_layout.addWidget(source_group)

    preview_text = QTextEdit()
    preview_text.setReadOnly(True)
    preview_text.setMinimumHeight(150)
    preview_text.setPlaceholderText("ستظهر هنا بيانات المهارة ونتيجة فحص الأمان قبل التثبيت.")
    skills_layout.addWidget(preview_text)

    install_row = QHBoxLayout()
    install_button = QPushButton("تثبيت المهارة بعد المراجعة")
    install_button.setEnabled(False)
    refresh_skills_button = QPushButton("تحديث القائمة")
    install_row.addWidget(install_button)
    install_row.addWidget(refresh_skills_button)
    install_row.addStretch()
    skills_layout.addLayout(install_row)

    installed_group = QGroupBox("المهارات المتاحة لـ LUNA")
    installed_layout = QVBoxLayout(installed_group)
    filter_row = QHBoxLayout()
    installed_search = QLineEdit()
    installed_search.setPlaceholderText("ابحث في اسم المهارة أو وصفها...")
    category_filter = QComboBox()
    category_filter.addItem("كل التصنيفات", "")
    category_labels = {
        "development": "برمجة وتطوير",
        "design": "تصميم وواجهات",
        "research": "بحث وتحليل",
        "productivity": "إنتاجية ومهام",
        "media": "صوت وصورة",
        "other": "أخرى",
    }
    for category, label in category_labels.items():
        category_filter.addItem(label, category)
    favorites_only = QCheckBox("المفضلة فقط")
    filter_row.addWidget(installed_search, 2)
    filter_row.addWidget(category_filter, 1)
    filter_row.addWidget(favorites_only)
    installed_layout.addLayout(filter_row)
    skills_list = QListWidget()
    skills_list.setMinimumHeight(170)
    installed_layout.addWidget(skills_list, 1)
    skill_actions = QHBoxLayout()
    favorite_skill_button = QPushButton("إضافة للمفضلة")
    update_skill_button = QPushButton("تحديث المهارة")
    update_skill_button.setEnabled(False)
    remove_skill_button = QPushButton("إزالة المحددة")
    remove_skill_button.setEnabled(False)
    skill_actions.addWidget(favorite_skill_button)
    skill_actions.addWidget(update_skill_button)
    skill_actions.addWidget(remove_skill_button)
    installed_layout.addLayout(skill_actions)
    rating_row = QHBoxLayout()
    rating_label = QLabel("تقييمك المحلي:")
    rating_combo = QComboBox()
    rating_combo.addItem("اختر تقييمًا", None)
    for score in range(1, 6):
        rating_combo.addItem("★" * score + f" ({score}/5)", score)
    rate_skill_button = QPushButton("حفظ التقييم")
    rate_skill_button.setEnabled(False)
    rating_row.addWidget(rating_label)
    rating_row.addWidget(rating_combo)
    rating_row.addWidget(rate_skill_button)
    rating_row.addStretch()
    installed_layout.addLayout(rating_row)
    skills_layout.addWidget(installed_group, 1)

    catalog_group = QGroupBox("مصادر مفتوحة للاستكشاف")
    catalog_layout = QVBoxLayout(catalog_group)
    for item in manager.catalog_sources():
        link = QLabel(
            f'<a href="{item["url"]}">{item["name"]}</a> — {item["description"]} '
            f'<span style="color:gray">({item["license"]})</span>'
        )
        link.setTextFormat(Qt.RichText)
        link.setOpenExternalLinks(True)
        link.setWordWrap(True)
        catalog_layout.addWidget(link)
    skills_layout.addWidget(catalog_group)
    tabs.addTab(skills_page, "المهارات")


    # ------------------------------ GitHub discovery
    catalog_page = QWidget()
    catalog_layout = QVBoxLayout(catalog_page)
    catalog_intro = QLabel(
        "ابحث في مستودعات GitHub العامة التي تنشر مهارات Agent Skills. "
        "المفضّلة والنجوم تساعدك في الاختيار فقط؛ لا تعني أن المهارة آمنة أو موصى بها تلقائيًا."
    )
    catalog_intro.setWordWrap(True)
    catalog_intro.setObjectName("workspaceCardHint")
    catalog_layout.addWidget(catalog_intro)
    catalog_search_row = QHBoxLayout()
    catalog_query = QLineEdit()
    catalog_query.setPlaceholderText("مثال: design، coding، research، productivity...")
    search_catalog_button = QPushButton("بحث في GitHub")
    catalog_search_row.addWidget(catalog_query, 1)
    catalog_search_row.addWidget(search_catalog_button)
    catalog_layout.addLayout(catalog_search_row)
    repository_list = QListWidget()
    repository_list.setMinimumHeight(170)
    catalog_layout.addWidget(QLabel("مستودعات المهارات"))
    catalog_layout.addWidget(repository_list, 1)
    inspect_repository_button = QPushButton("استكشاف المهارات داخل المستودع المحدد")
    inspect_repository_button.setEnabled(False)
    catalog_layout.addWidget(inspect_repository_button)
    available_skills_list = QListWidget()
    available_skills_list.setMinimumHeight(150)
    catalog_layout.addWidget(QLabel("المهارات التي تم العثور عليها"))
    catalog_layout.addWidget(available_skills_list, 1)
    use_catalog_skill_button = QPushButton("استخدام رابط المهارة المحددة للمعاينة والتثبيت")
    use_catalog_skill_button.setEnabled(False)
    catalog_layout.addWidget(use_catalog_skill_button)
    catalog_status = QLabel("البحث يستخدم واجهة GitHub العامة وقد يخضع لحدود الطلبات.")
    catalog_status.setWordWrap(True)
    catalog_status.setObjectName("workspaceCardHint")
    catalog_layout.addWidget(catalog_status)
    tabs.addTab(catalog_page, "اكتشف مهارات")

    # ------------------------------ MCP servers
    mcp_page = QWidget()
    mcp_layout = QVBoxLayout(mcp_page)
    mcp_note = QLabel(
        "أضف عنوان خادم MCP ومتغير اسم المفتاح فقط. لا تكتب قيمة المفتاح هنا ولا تحفظها في "
        "integrations.json؛ ضع القيمة محليًا في متغير البيئة المشار إليه."
    )
    mcp_note.setWordWrap(True)
    mcp_note.setObjectName("workspaceCardHint")
    mcp_layout.addWidget(mcp_note)

    mcp_form_group = QGroupBox("تسجيل خادم MCP مخصص")
    mcp_form = QFormLayout(mcp_form_group)
    server_name = QLineEdit()
    server_name.setPlaceholderText("my_server")
    server_label = QLineEdit()
    server_label.setPlaceholderText("اسم الخادم الظاهر")
    server_url = QLineEdit()
    server_url.setPlaceholderText("https://example.com/mcp")
    key_env = QLineEdit()
    key_env.setPlaceholderText("MY_SERVER_API_KEY (اختياري)")
    key_header = QLineEdit("Authorization")
    key_prefix = QLineEdit("Bearer ")
    mcp_form.addRow("المعرّف", server_name)
    mcp_form.addRow("الاسم", server_label)
    mcp_form.addRow("عنوان MCP", server_url)
    mcp_form.addRow("اسم متغير المفتاح", key_env)
    mcp_form.addRow("ترويسة المفتاح", key_header)
    mcp_form.addRow("بادئة المفتاح", key_prefix)
    mcp_layout.addWidget(mcp_form_group)

    mcp_actions = QHBoxLayout()
    add_mcp_button = QPushButton("إضافة الخادم")
    refresh_mcp_button = QPushButton("تحديث القائمة")
    mcp_actions.addWidget(add_mcp_button)
    mcp_actions.addWidget(refresh_mcp_button)
    mcp_actions.addStretch()
    mcp_layout.addLayout(mcp_actions)

    mcp_servers = QListWidget()
    mcp_layout.addWidget(mcp_servers, 1)
    remove_mcp_button = QPushButton("إزالة الخادم المحدد")
    mcp_layout.addWidget(remove_mcp_button)
    tabs.addTab(mcp_page, "خوادم MCP")

    pending_preview = {"value": None, "closed": False}
    workers = []
    bridges = []
    installed_cache = {}
    def mark_bridges_closed(_result):
        pending_preview["closed"] = True
        for bridge in bridges:
            bridge.closed = True
    dialog.finished.connect(mark_bridges_closed)

    def refresh_skill_actions():
        current = skills_list.currentItem()
        data = installed_cache.get(current.data(Qt.UserRole), {}) if current else {}
        selected = bool(current)
        managed = bool(data.get("managed_by_veio"))
        favorite_skill_button.setEnabled(selected)
        favorite_skill_button.setText(
            "إزالة من المفضلة" if data.get("favorite") else "إضافة للمفضلة"
        )
        update_skill_button.setEnabled(selected and managed)
        remove_skill_button.setEnabled(selected and managed)
        rate_skill_button.setEnabled(selected)

    def refresh_skills():
        skills_list.clear()
        installed_cache.clear()
        try:
            rows = manager.list_installed_skills()
        except Exception as exc:
            preview_text.setPlainText("تعذر تحديث قائمة المهارات: " + str(exc)[:500])
            return
        query = installed_search.text().strip().casefold()
        selected_category = category_filter.currentData()
        favorites = favorites_only.isChecked()
        rows.sort(key=lambda item: (not bool(item.get("favorite")), str(item.get("name", "")).casefold()))
        for item in rows:
            name = str(item.get("name", ""))
            description = str(item.get("description", ""))
            if query and query not in name.casefold() and query not in description.casefold():
                continue
            if selected_category and item.get("category") != selected_category:
                continue
            if favorites and not item.get("favorite"):
                continue
            installed_cache[name] = item
            managed = bool(item.get("managed_by_veio"))
            marker = "مثبتة" if managed else "مدمجة"
            star = "★ " if item.get("favorite") else ""
            rating = f" | تقييمك: {item['rating']}/5" if item.get("rating") else ""
            category = category_labels.get(item.get("category"), "أخرى")
            widget = QListWidgetItem(
                f"{star}{name} — {marker}{rating}\n{category} · {description}"
            )
            widget.setData(Qt.UserRole, name)
            widget.setData(Qt.UserRole + 1, managed)
            if item.get("source"):
                widget.setToolTip(str(item["source"]))
            skills_list.addItem(widget)
        refresh_skill_actions()

    def refresh_mcp():
        mcp_servers.clear()
        try:
            rows = manager.list_mcp_servers()
        except Exception as exc:
            mcp_servers.addItem("تعذر قراءة إعدادات الخوادم: " + str(exc)[:300])
            return
        for item in rows:
            configured = "المفتاح موجود" if item.get("configured") else "متغير المفتاح غير مضبوط"
            row = QListWidgetItem(
                f"{item.get('label')} [{item.get('name')}] — {configured}\n{item.get('url')}"
            )
            row.setData(Qt.UserRole, item.get("name"))
            mcp_servers.addItem(row)

    def preview_skill():
        url = source_input.text().strip()
        if not url:
            QMessageBox.information(dialog, "مصدر المهارة", "أدخل رابط مستودع GitHub أو رابط مجلد المهارة.")
            return
        pending_preview["value"] = None
        install_button.setEnabled(False)
        preview_button.setEnabled(False)
        preview_text.setPlainText("جارٍ تنزيل المصدر والتحقق من بنية المهارة وفحص الملفات...")
        worker = _SkillPreviewWorker(manager, url)
        bridge = _PreviewBridge(dialog)
        bridges.append(bridge)
        workers.append(worker)

        def ready(preview):
            if pending_preview["closed"]:
                return
            pending_preview["value"] = preview
            audit = manager.format_audit(preview.audit)
            summary = (
                f"المهارة: {preview.name}\n"
                f"الوصف: {preview.description}\n"
                f"المصدر: {preview.owner}/{preview.repository} @ {preview.revision}\n"
                f"الملفات المختارة: {len(preview.files)} | الملفات المتروكة: {len(preview.skipped_files)}\n\n"
                f"{audit}\n\n"
                "لم يتم تثبيت أي ملف بعد. راجع النتيجة ثم اضغط زر التثبيت."
            )
            preview_text.setPlainText(summary)
            risk = str(preview.audit.get("risk_level", "unknown"))
            install_button.setEnabled(risk not in {"critical", "unknown"})
            preview_button.setEnabled(True)

        def failed(message):
            if pending_preview["closed"]:
                return
            pending_preview["value"] = None
            preview_text.setPlainText("فشل فحص المصدر:\n" + message)
            install_button.setEnabled(False)
            preview_button.setEnabled(True)

        bridge.ready_callback = ready
        bridge.failed_callback = failed
        worker.preview_ready.connect(bridge.deliver_preview)
        worker.failed.connect(bridge.deliver_failure)
        _ACTIVE_EXTENSION_WORKERS.add(worker)
        worker.finished.connect(lambda worker=worker: _ACTIVE_EXTENSION_WORKERS.discard(worker))
        worker.finished.connect(lambda: workers.remove(worker) if worker in workers else None)
        worker.start()

    def install_preview():
        preview = pending_preview["value"]
        if preview is None:
            return
        risk = str(preview.audit.get("risk_level", "unknown"))
        incomplete = bool(preview.audit.get("truncated"))
        if risk in {"critical", "unknown"}:
            QMessageBox.warning(dialog, "تم رفض التثبيت", "نتيجة الفحص حرجة أو غير معروفة؛ لن يتم تثبيت المهارة.")
            return
        allow_high = risk == "high" or incomplete
        title = "تأكيد تثبيت مهارة ذات مؤشرات مرتفعة" if allow_high else "تأكيد تثبيت المهارة"
        prompt = (
            f"تثبيت المهارة {preview.name} من {preview.owner}/{preview.repository}؟\n\n"
            "ستظل المهارة تعليمات غير موثوقة. لن يتم تشغيل ملفات scripts أو منحها صلاحيات."
        )
        if allow_high:
            prompt += "\n\nتحذير: الفحص أظهر مؤشرات مرتفعة أو لم يكتمل. لا توافق إلا بعد مراجعة التفاصيل أعلاه."
        answer = QMessageBox.warning(
            dialog, title, prompt,
            QMessageBox.Yes | QMessageBox.Cancel,
            QMessageBox.Cancel,
        ) if allow_high else QMessageBox.question(
            dialog, title, prompt,
            QMessageBox.Yes | QMessageBox.Cancel,
            QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        try:
            result = manager.install_skill_preview(preview, allow_high_risk=allow_high)
            pending_preview["value"] = None
            install_button.setEnabled(False)
            preview_text.setPlainText(
                f"تم تثبيت {result['name']} بنجاح.\n"
                f"عدد الملفات: {result['files']} | مستوى الفحص: {result['risk_level']}\n"
                "أصبحت المهارة متاحة لـ LUNA في المحادثات والمهام المناسبة."
            )
            refresh_skills()
        except Exception as exc:
            QMessageBox.critical(dialog, "تعذر التثبيت", str(exc)[:1000])

    def remove_skill():
        item = skills_list.currentItem()
        if item is None:
            return
        name = item.data(Qt.UserRole)
        managed = item.data(Qt.UserRole + 1)
        if not managed:
            QMessageBox.information(dialog, "مهارة مدمجة", "لا يمكن حذف المهارات المدمجة من مدير إضافات المستخدم.")
            return
        answer = QMessageBox.question(
            dialog, "إزالة مهارة",
            f"إزالة المهارة {name} من مساحة المستخدم؟ لن يتم حذف المهارات المدمجة.",
            QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        try:
            manager.uninstall_skill(name)
            refresh_skills()
            preview_text.setPlainText(f"تمت إزالة {name} من مساحة المستخدم.")
        except Exception as exc:
            QMessageBox.critical(dialog, "تعذر الإزالة", str(exc)[:800])


    def _run_async(operation, args, on_success, on_failure):
        bridge = _PreviewBridge(dialog)
        bridges.append(bridge)
        bridge.ready_callback = on_success
        bridge.failed_callback = on_failure
        worker = _ExtensionOperationWorker(manager, operation, args)
        workers.append(worker)
        worker.result_ready.connect(bridge.deliver_preview)
        worker.failed.connect(bridge.deliver_failure)
        _ACTIVE_EXTENSION_WORKERS.add(worker)
        worker.finished.connect(lambda worker=worker: _ACTIVE_EXTENSION_WORKERS.discard(worker))
        worker.finished.connect(lambda: workers.remove(worker) if worker in workers else None)
        worker.start()

    def search_catalog():
        query = catalog_query.text().strip()
        repository_list.clear()
        available_skills_list.clear()
        inspect_repository_button.setEnabled(False)
        use_catalog_skill_button.setEnabled(False)
        search_catalog_button.setEnabled(False)
        catalog_status.setText("جارٍ البحث في مستودعات GitHub العامة...")
        def success(rows):
            search_catalog_button.setEnabled(True)
            repository_list.clear()
            for row in rows:
                item = QListWidgetItem(
                    f"{row['full_name']}  ★ {row['stars']}\n"
                    f"{row['description']}\nالترخيص: {row['license']} · الفرع: {row['default_branch']}"
                )
                item.setData(Qt.UserRole, row)
                repository_list.addItem(item)
            catalog_status.setText(
                f"تم العثور على {len(rows)} مستودع. اختر مستودعًا ثم استكشف المهارات الموجودة داخله."
                if rows else "لم تظهر نتائج. جرّب كلمة عامة مثل coding أو design أو استخدم رابطًا مباشرًا."
            )
        def failure(message):
            search_catalog_button.setEnabled(True)
            catalog_status.setText("تعذر البحث: " + message)
        _run_async("search_github_skill_repositories", (query, 12), success, failure)

    def inspect_repository():
        selected = repository_list.currentItem()
        row = selected.data(Qt.UserRole) if selected else None
        if not isinstance(row, dict):
            return
        inspect_repository_button.setEnabled(False)
        available_skills_list.clear()
        catalog_status.setText("جارٍ قراءة شجرة الملفات والبحث عن SKILL.md...")
        def success(rows):
            inspect_repository_button.setEnabled(True)
            available_skills_list.clear()
            for skill in rows:
                note = " · الشجرة كبيرة وقد تكون النتائج غير مكتملة" if skill.get("tree_truncated") else ""
                item = QListWidgetItem(f"{skill['name']}  ·  {skill['folder']}{note}")
                item.setData(Qt.UserRole, skill)
                available_skills_list.addItem(item)
            use_catalog_skill_button.setEnabled(bool(rows))
            catalog_status.setText(
                f"تم العثور على {len(rows)} مهارة. اختر مهارة لتحميل رابطها في تبويب التثبيت."
                if rows else "لم يتم العثور على ملفات SKILL.md في هذا المستودع."
            )
        def failure(message):
            inspect_repository_button.setEnabled(True)
            catalog_status.setText("تعذر استكشاف المستودع: " + message)
        _run_async(
            "list_repository_skills",
            (row.get("url", ""), row.get("default_branch", "main")),
            success,
            failure,
        )

    def use_selected_catalog_skill():
        selected = available_skills_list.currentItem()
        skill = selected.data(Qt.UserRole) if selected else None
        if not isinstance(skill, dict):
            return
        source_input.setText(skill.get("url", ""))
        tabs.setCurrentWidget(skills_page)
        preview_text.setPlainText(
            f"تم اختيار {skill.get('name')} من {skill.get('repository')}.\n"
            "اضغط «فحص المصدر ومعاينته» لمراجعة الملفات ونتيجة الأمان قبل التثبيت."
        )

    def selected_skill_name():
        selected = skills_list.currentItem()
        return selected.data(Qt.UserRole) if selected else None

    def toggle_skill_favorite():
        name = selected_skill_name()
        if not name:
            return
        try:
            current = manager.get_skill_preferences(name).get("favorite", False)
            manager.set_skill_favorite(name, not current)
            refresh_skills()
            preview_text.setPlainText(
                f"{name}: {'تمت الإضافة إلى' if not current else 'تمت الإزالة من'} المفضلة."
            )
        except Exception as exc:
            QMessageBox.critical(dialog, "تعذر تحديث المفضلة", str(exc)[:800])

    def save_skill_rating():
        name = selected_skill_name()
        rating = rating_combo.currentData()
        if not name or rating is None:
            QMessageBox.information(dialog, "تقييم المهارة", "اختر تقييمًا من نجمة إلى خمس نجوم.")
            return
        try:
            manager.set_skill_rating(name, rating)
            refresh_skills()
            preview_text.setPlainText(f"تم حفظ تقييمك المحلي للمهارة {name}: {rating}/5.")
        except Exception as exc:
            QMessageBox.critical(dialog, "تعذر حفظ التقييم", str(exc)[:800])

    def update_skill():
        name = selected_skill_name()
        item = installed_cache.get(name, {})
        if not name or not item.get("managed_by_veio"):
            return
        answer = QMessageBox.question(
            dialog, "تحديث المهارة",
            f"تنزيل أحدث نسخة من المصدر المسجل للمهارة {name}؟\n"
            "سيتم فحص الملفات الجديدة أولًا، وإنشاء نسخة احتياطية مؤقتة أثناء الاستبدال.",
            QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        update_skill_button.setEnabled(False)
        preview_text.setPlainText(f"جارٍ فحص آخر إصدار من {name}...")
        def success(result):
            refresh_skills()
            update_skill_button.setEnabled(True)
            preview_text.setPlainText(
                f"{result.get('message', 'اكتمل التحديث.')}\n"
                f"المهارة: {result.get('name')} · الإصدار: {result.get('revision')}"
            )
        def failure(message):
            update_skill_button.setEnabled(True)
            preview_text.setPlainText("تعذر تحديث المهارة:\n" + message)
        _run_async("update_installed_skill", (name,), success, failure)

    def add_mcp():
        try:
            result = manager.add_mcp_server(
                name=server_name.text(),
                label=server_label.text(),
                url=server_url.text(),
                key_env=key_env.text(),
                key_header=key_header.text(),
                key_prefix=key_prefix.text(),
            )
            refresh_mcp()
            QMessageBox.information(
                dialog, "تمت إضافة خادم MCP",
                f"تم حفظ {result['label']} في إعدادات VEIO.\n"
                "لم يتم الاتصال بالخادم بعد. استخدم مركز التكاملات لاختبار الاتصال مع موافقة الشبكة."
            )
        except Exception as exc:
            QMessageBox.critical(dialog, "تعذر إضافة الخادم", str(exc)[:1000])

    def remove_mcp():
        item = mcp_servers.currentItem()
        if item is None:
            return
        name = item.data(Qt.UserRole)
        if not name:
            return
        answer = QMessageBox.question(
            dialog, "إزالة خادم MCP",
            f"إزالة إعداد الخادم {name} من integrations.json؟",
            QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        try:
            manager.remove_mcp_server(name)
            refresh_mcp()
        except Exception as exc:
            QMessageBox.critical(dialog, "تعذر إزالة الخادم", str(exc)[:800])

    preview_button.clicked.connect(preview_skill)
    install_button.clicked.connect(install_preview)
    refresh_skills_button.clicked.connect(refresh_skills)
    remove_skill_button.clicked.connect(remove_skill)
    favorite_skill_button.clicked.connect(toggle_skill_favorite)
    update_skill_button.clicked.connect(update_skill)
    rate_skill_button.clicked.connect(save_skill_rating)
    skills_list.currentItemChanged.connect(lambda *_args: (
        refresh_skill_actions(),
        rating_combo.setCurrentIndex(
            next((i for i in range(rating_combo.count())
                  if rating_combo.itemData(i) == installed_cache.get(selected_skill_name(), {}).get("rating")), 0)
        )
    ))
    installed_search.textChanged.connect(lambda *_args: refresh_skills())
    category_filter.currentIndexChanged.connect(lambda *_args: refresh_skills())
    favorites_only.toggled.connect(lambda *_args: refresh_skills())
    search_catalog_button.clicked.connect(search_catalog)
    inspect_repository_button.clicked.connect(inspect_repository)
    use_catalog_skill_button.clicked.connect(use_selected_catalog_skill)
    repository_list.currentItemChanged.connect(
        lambda current, _previous: inspect_repository_button.setEnabled(current is not None)
    )
    available_skills_list.currentItemChanged.connect(
        lambda current, _previous: use_catalog_skill_button.setEnabled(current is not None)
    )
    add_mcp_button.clicked.connect(add_mcp)
    refresh_mcp_button.clicked.connect(refresh_mcp)
    remove_mcp_button.clicked.connect(remove_mcp)
    refresh_skills()
    refresh_mcp()

    close_button = QPushButton("إغلاق")
    close_button.clicked.connect(dialog.accept)
    outer.addWidget(close_button)
    dialog.exec()
