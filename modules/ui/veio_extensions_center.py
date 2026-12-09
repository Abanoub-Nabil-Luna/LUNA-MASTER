# -*- coding: utf-8 -*-
"""VEIO Extensions Center — UI for skill installs and MCP configuration."""
from __future__ import annotations

from PySide6.QtCore import Qt, QThread, Signal, Slot, QObject
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QTabWidget, QWidget, QListWidget, QListWidgetItem, QTextEdit,
    QFormLayout, QMessageBox, QGroupBox,
)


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
    skills_list = QListWidget()
    skills_list.setMinimumHeight(170)
    installed_layout.addWidget(skills_list)
    remove_skill_button = QPushButton("إزالة المهارة المحددة من مساحة المستخدم")
    installed_layout.addWidget(remove_skill_button)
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
    def mark_bridges_closed(_result):
        pending_preview["closed"] = True
        for bridge in bridges:
            bridge.closed = True
    dialog.finished.connect(mark_bridges_closed)

    def refresh_skills():
        skills_list.clear()
        try:
            rows = manager.list_installed_skills()
        except Exception as exc:
            preview_text.setPlainText("تعذر تحديث قائمة المهارات: " + str(exc)[:500])
            return
        for item in rows:
            managed = bool(item.get("managed_by_veio"))
            marker = "مثبتة في مساحة المستخدم" if managed else "مدمجة مع VEIO"
            widget = QListWidgetItem(f"{item.get('name')} — {marker}\n{item.get('description', '')}")
            widget.setData(Qt.UserRole, item.get("name"))
            widget.setData(Qt.UserRole + 1, managed)
            if item.get("source"):
                widget.setToolTip(str(item["source"]))
            skills_list.addItem(widget)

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
    add_mcp_button.clicked.connect(add_mcp)
    refresh_mcp_button.clicked.connect(refresh_mcp)
    remove_mcp_button.clicked.connect(remove_mcp)
    refresh_skills()
    refresh_mcp()

    close_button = QPushButton("إغلاق")
    close_button.clicked.connect(dialog.accept)
    outer.addWidget(close_button)
    dialog.exec()
