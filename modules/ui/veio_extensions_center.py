# -*- coding: utf-8 -*-
"""VEIO Extensions Center — UI for skill installs and MCP configuration."""
from __future__ import annotations

import json

from modules.ui.i18n import active_language, translate_block, translate_text

from PySide6.QtCore import QObject, QThread, Qt, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


_ACTIVE_EXTENSION_WORKERS = set()


def _tr(value):
    return translate_block(value, active_language())


def _reset_installed_skill_filters(search_input, category_filter, favorites_only):
    """Clear active list filters before navigating to a bundled skill."""
    search_input.clear()
    category_filter.setCurrentIndex(0)
    favorites_only.setChecked(False)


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

    def __init__(self, manager, source: str, source_kind: str = "github", parent=None):
        super().__init__(parent)
        self.manager = manager
        self.source = source
        self.source_kind = source_kind

    def run(self):
        try:
            if self.source_kind == "manifest":
                result = self.manager.preview_skill_from_manifest(self.source)
            elif self.source_kind == "archive":
                result = self.manager.preview_skill_from_archive(self.source)
            elif self.source_kind == "directory":
                result = self.manager.preview_skill_from_directory(self.source)
            elif self.source_kind == "claude_plugin":
                result = self.manager.preview_claude_plugin_from_archive(self.source)
            elif self.source_kind == "claude_github":
                result = self.manager.preview_claude_plugin_from_github(self.source)
            else:
                result = self.manager.preview_skill_from_github(self.source)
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



class _PluginExecutionWorker(QThread):
    result_ready = Signal(object)
    failed = Signal(str)

    def __init__(self, runtime, plugin_id: str, payload: dict, authorize_request, parent=None):
        super().__init__(parent)
        self.runtime = runtime
        self.plugin_id = plugin_id
        self.payload = dict(payload)
        self.authorize_request = authorize_request

    def run(self):
        try:
            result = self.runtime.execute(
                self.plugin_id,
                self.payload,
                authorize_request=self.authorize_request,
            )
            self.result_ready.emit(result)
        except Exception as exc:
            self.failed.emit(str(exc)[:1400])



class _SignedPluginOperationWorker(QThread):
    """Run Sigstore/TUF network verification away from the Qt GUI thread."""

    result_ready = Signal(object)
    failed = Signal(str)

    def __init__(self, operation, parent=None):
        super().__init__(parent)
        self.operation = operation

    def run(self):
        try:
            self.result_ready.emit(self.operation())
        except Exception as exc:
            self.failed.emit(str(exc)[:1400])


def open_signed_plugin_import_dialog(parent, plugin_runtime, on_installed=None):
    """Import a GitHub-release plugin only after Sigstore identity verification."""
    if plugin_runtime is None:
        QMessageBox.warning(parent, "استيراد إضافة موقّعة", "محرك إضافات Python غير متاح.")
        return
    try:
        from loky_plugin_signatures import SignedPluginPackageManager
    except Exception:
        QMessageBox.warning(parent, "استيراد إضافة موقّعة", "وحدة التحقق الاختيارية غير متاحة في هذه النسخة.")
        return

    manager = SignedPluginPackageManager(plugin_runtime)
    dialog = QDialog(parent)
    dialog.setWindowTitle(_tr("استيراد حزمة Python موقّعة — VEIO"))
    dialog.setMinimumWidth(680)
    dialog.resize(760, 680)
    dialog.setLayoutDirection(Qt.RightToLeft)
    layout = QVBoxLayout(dialog)

    title = QLabel("استيراد إضافة من إصدار GitHub موثّق")
    title.setObjectName("pageTitle")
    layout.addWidget(title)
    description = QLabel(
        "لا يتم فك الحزمة أو تثبيتها قبل نجاح Sigstore. يجب أن يطابق التوقيع مستودع GitHub "
        "وملف Workflow وحدث release ووسم الإصدار المحددين أدناه. بعد التحقق، يتم قبول "
        "veio-plugin.json وplugin.py فقط، ثم تمر الإضافة عبر نفس مدقق ومثبّت VEIO الحالي."
    )
    description.setWordWrap(True)
    description.setObjectName("workspaceCardHint")
    layout.addWidget(description)

    form_group = QGroupBox("ملفات الحزمة وهوية الناشر")
    form = QFormLayout(form_group)
    archive_path = QLineEdit()
    archive_path.setPlaceholderText("اختر ملف ZIP الموقّع")
    bundle_path = QLineEdit()
    bundle_path.setPlaceholderText("اختر ملف .sigstore.json المصاحب")
    repository = QLineEdit()
    repository.setPlaceholderText("owner/repository")
    workflow_name = QLineEdit("release")
    workflow_path = QLineEdit(".github/workflows/release.yml")
    workflow_ref = QLineEdit()
    workflow_ref.setPlaceholderText("refs/tags/v1.0.0")

    archive_row = QHBoxLayout()
    archive_row.addWidget(archive_path, 1)
    archive_browse = QPushButton("اختيار ZIP")
    archive_row.addWidget(archive_browse)
    bundle_row = QHBoxLayout()
    bundle_row.addWidget(bundle_path, 1)
    bundle_browse = QPushButton("اختيار التوقيع")
    bundle_row.addWidget(bundle_browse)
    form.addRow("حزمة الإضافة", archive_row)
    form.addRow("ملف Sigstore", bundle_row)
    form.addRow("مستودع GitHub", repository)
    form.addRow("اسم Workflow (خاصية name)", workflow_name)
    form.addRow("مسار ملف Workflow", workflow_path)
    form.addRow("وسم الإصدار", workflow_ref)
    form.addRow("حدث GitHub", QLabel("release فقط"))
    layout.addWidget(form_group)

    note = QLabel(
        "التوقيع يثبت أن هذه البايتات صدرت عن Workflow المطابق للهوية المحددة؛ "
        "ولا يعني أن الكود خالٍ من السلوك الضار. التثبيت لا يشغّل الكود."
    )
    note.setWordWrap(True)
    note.setObjectName("workspaceCardHint")
    layout.addWidget(note)

    preview_button = QPushButton("التحقق من التوقيع ومعاينة الإضافة")
    preview_button.setEnabled(False)
    install_button = QPushButton("تثبيت الحزمة بعد التحقق")
    install_button.setEnabled(False)
    actions = QHBoxLayout()
    actions.addWidget(preview_button)
    actions.addWidget(install_button)
    actions.addStretch()
    layout.addLayout(actions)

    status = QLabel("اختر الملفين وأدخل هوية Workflow التي وقّعت الإصدار.")
    status.setWordWrap(True)
    layout.addWidget(status)
    preview_text = QTextEdit()
    preview_text.setReadOnly(True)
    preview_text.setPlaceholderText("ستظهر هنا نتيجة التحقق وبصمة الحزمة ومعاينة ملفات الإضافة.")
    layout.addWidget(preview_text, 1)

    state = {"closed": False, "preview": None, "request": None}
    workers = []
    bridges = []

    def invalidate_preview(*_args):
        state["preview"] = None
        state["request"] = None
        install_button.setEnabled(False)

    for field in (archive_path, bundle_path, repository, workflow_name, workflow_path, workflow_ref):
        field.textChanged.connect(invalidate_preview)

    def browse_archive():
        path, _kind = QFileDialog.getOpenFileName(
            dialog, "اختيار حزمة إضافة", "", "Plugin packages (*.zip);;All files (*.*)"
        )
        if path:
            archive_path.setText(path)

    def browse_bundle():
        path, _kind = QFileDialog.getOpenFileName(
            dialog, "اختيار توقيع Sigstore", "", "Sigstore bundles (*.sigstore.json *.json);;All files (*.*)"
        )
        if path:
            bundle_path.setText(path)

    def run_background(operation, on_success):
        bridge = _PreviewBridge(dialog)
        bridges.append(bridge)
        bridge.ready_callback = on_success
        bridge.failed_callback = lambda message: (
            status.setText(_tr("فشل التحقق أو التثبيت: " + message)),
            preview_button.setEnabled(True),
            install_button.setEnabled(False),
        )
        worker = _SignedPluginOperationWorker(operation)
        workers.append(worker)
        worker.result_ready.connect(bridge.deliver_preview)
        worker.failed.connect(bridge.deliver_failure)
        _ACTIVE_EXTENSION_WORKERS.add(worker)
        worker.finished.connect(lambda worker=worker: _ACTIVE_EXTENSION_WORKERS.discard(worker))
        worker.finished.connect(lambda worker=worker: workers.remove(worker) if worker in workers else None)
        worker.start()

    def start_preview():
        invalidate_preview()
        archive = archive_path.text().strip()
        bundle = bundle_path.text().strip()
        repo = repository.text().strip()
        workflow = workflow_name.text().strip()
        workflow_file = workflow_path.text().strip()
        ref = workflow_ref.text().strip()
        if not all((archive, bundle, repo, workflow, workflow_file, ref)):
            QMessageBox.information(dialog, "بيانات ناقصة", "اختر ملف ZIP وملف التوقيع واكتب المستودع واسم Workflow ومسار ملفه ووسم الإصدار.")
            return
        request = {
            "archive_path": archive,
            "bundle_path": bundle,
            "repository": repo,
            "workflow_name": workflow,
            "workflow_path": workflow_file,
            "workflow_ref": ref,
        }
        preview_button.setEnabled(False)
        status.setText(_tr("جارٍ التحقق من Sigstore وجذر الثقة وسجل الشفافية..."))
        preview_text.setPlainText(_tr("لم يتم تثبيت شيء. يتم التحقق من الملف المحدد في الخلفية."))
        def operation():
            return manager.preview_signed_archive(**request)
        def succeeded(result):
            if state["closed"]:
                return
            state["preview"] = result
            state["request"] = request
            verification = result["signature_verification"]
            preview_text.setPlainText(
                f"الإضافة: {result['name']} ({result['id']})\n"
                f"الإصدار: {result['version']}\n"
                f"بصمة مصدر Python: {result['source_sha256']}\n"
                f"بصمة manifest: {result['manifest_sha256']}\n"
                f"بصمة ZIP الموقّع: {verification['archive_sha256']}\n\n"
                "هوية الناشر التي تم التحقق منها:\n"
                f"المستودع: {verification['repository']}\n"
                f"اسم Workflow: {verification['workflow_name']}\n"
                f"ملف Workflow: {verification['workflow_path']}\n"
                f"المرجع: {verification['workflow_ref']}\n"
                f"الحدث: {verification['workflow_trigger']}\n"
                f"الطريقة: {verification['method']}\n\n"
                "معاينة plugin.py (لم يتم تشغيله):\n"
                f"{result['source_preview']}"
            )
            status.setText(_tr("نجح التحقق من توقيع وهوية الإصدار. راجع الكود قبل التثبيت."))
            preview_button.setEnabled(True)
            install_button.setEnabled(True)
        run_background(operation, succeeded)

    def start_install():
        preview = state["preview"]
        request = state["request"]
        if not isinstance(preview, dict) or not isinstance(request, dict):
            return
        answer = QMessageBox.warning(
            dialog,
            "تأكيد تثبيت حزمة موثّقة",
            f"تثبيت {preview['name']} ({preview['id']}) الإصدار {preview['version']}؟\n\n"
            f"المستودع: {request['repository']}\n"
            f"اسم Workflow: {request['workflow_name']}\n"
            f"ملفه: {request['workflow_path']}\n"
            f"الوسم: {request['workflow_ref']}\n\n"
            "سيُعاد التحقق من التوقيع قبل التثبيت. لن يتم تشغيل الإضافة.",
            QMessageBox.Yes | QMessageBox.Cancel,
            QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        install_button.setEnabled(False)
        preview_button.setEnabled(False)
        status.setText(_tr("جارٍ إعادة التحقق من التوقيع ثم تثبيت الملفين المسموحين..."))
        def operation():
            return manager.install_signed_archive(
                **request,
                expected_source_sha256=preview["source_sha256"],
                expected_archive_sha256=preview["signature_verification"]["archive_sha256"],
            )
        def succeeded(result):
            if state["closed"]:
                return
            state["preview"] = None
            state["request"] = None
            preview_button.setEnabled(True)
            install_button.setEnabled(False)
            status.setText(_tr("تم التحقق والتثبيت بنجاح. لم يتم تشغيل الإضافة."))
            preview_text.setPlainText(
                f"تم تثبيت {result['name']} ({result['id']}) الإصدار {result['version']}.\n"
                f"بصمة المصدر: {result['source_sha256']}\n"
                f"الناشر: {result['signature_verification']['repository']}\n"
                "التشغيل ما زال يحتاج محرك Eryx وموافقة VEIO المنفصلة لكل تشغيل."
            )
            if callable(on_installed):
                on_installed()
        run_background(operation, succeeded)

    archive_browse.clicked.connect(browse_archive)
    bundle_browse.clicked.connect(browse_bundle)
    preview_button.clicked.connect(start_preview)
    install_button.clicked.connect(start_install)

    def mark_closed(_result):
        state["closed"] = True
        for bridge in bridges:
            bridge.closed = True

    dialog.finished.connect(mark_closed)
    close_button = QPushButton("إغلاق")
    close_button.clicked.connect(dialog.accept)
    layout.addWidget(close_button)
    dialog.exec()



_CLASSIC_EXTENSIONS_QSS = """
QDialog#veioExtensionsCenter, QWidget#veioExtensionsCenter {
    background: #0b1420;
    color: #e8f3fb;
}
QLabel#pageTitle {
    color: #f4f8fc;
    font-size: 23px;
    font-weight: 700;
}
QLabel#workspaceCardHint {
    color: #a6b8c8;
    font-size: 12px;
}
QTabWidget::pane {
    border: 1px solid #26394a;
    border-radius: 14px;
    background: rgba(14, 25, 38, 238);
    top: -1px;
}
QTabBar::tab {
    color: #9eafbf;
    background: transparent;
    border: 1px solid transparent;
    border-radius: 11px;
    padding: 9px 16px;
    margin: 4px 3px;
}
QTabBar::tab:selected {
    color: #f5fbff;
    background: #1b3447;
    border-color: #2c7181;
}
QFrame#extensionStoreCard {
    background: rgba(19, 34, 49, 246);
    border: 1px solid #263f53;
    border-radius: 16px;
}
QFrame#extensionStoreCard:hover {
    background: rgba(23, 43, 59, 250);
    border-color: #3b94a5;
}
QLabel#extensionStoreIcon {
    background: #1b3548;
    border: 1px solid #31576b;
    border-radius: 12px;
    color: #77d9e4;
    font-size: 23px;
    font-weight: 700;
}
QLabel#extensionStoreName {
    color: #eff7fc;
    font-size: 15px;
    font-weight: 700;
}
QLabel#extensionStoreMeta {
    color: #82cbd4;
    font-size: 11px;
}
QLabel#extensionStoreDescription {
    color: #b4c3ce;
    font-size: 12px;
}
QLineEdit#extensionStoreSearch, QComboBox#extensionStoreCategory {
    color: #eaf3f9;
    background: #101f2e;
    border: 1px solid #30475a;
    border-radius: 18px;
    padding: 9px 13px;
    min-height: 22px;
}
QLineEdit#extensionStoreSearch:focus, QComboBox#extensionStoreCategory:focus {
    border-color: #53b9c6;
}
QComboBox QAbstractItemView {
    color: #eaf3f9;
    background: #101f2e;
    border: 1px solid #30475a;
    selection-background-color: #234b60;
    selection-color: #ffffff;
    padding: 5px;
}
QMenu {
    color: #eaf3f9;
    background: #101f2e;
    border: 1px solid #30475a;
    border-radius: 10px;
    padding: 5px;
}
QMenu::item {
    padding: 8px 22px;
    border-radius: 6px;
}
QMenu::item:selected {
    color: #ffffff;
    background: #234b60;
}
QPushButton#extensionPrimaryAction {
    color: #07161d;
    background: #6bd0d8;
    border: 1px solid #83dce2;
    border-radius: 10px;
    padding: 8px 13px;
    font-weight: 700;
}
QPushButton#extensionPrimaryAction:hover { background: #91e0e5; }
QPushButton#extensionPrimaryAction:disabled {
    color: #72848e;
    background: #253743;
    border-color: #344955;
}
QPushButton#extensionSecondaryAction {
    color: #d7e6ee;
    background: #172a3a;
    border: 1px solid #30485a;
    border-radius: 10px;
    padding: 8px 12px;
}
QPushButton#extensionSecondaryAction:hover {
    background: #203b4e;
    border-color: #477487;
}
QGroupBox {
    color: #e6f1f8;
    border: 1px solid #263d50;
    border-radius: 13px;
    margin-top: 12px;
    padding: 12px 10px 10px 10px;
    font-weight: 600;
}
QGroupBox::title { subcontrol-origin: margin; right: 14px; padding: 0 5px; }
QListWidget, QTextEdit {
    color: #dce9f1;
    background: #0e1b29;
    border: 1px solid #273d50;
    border-radius: 10px;
    padding: 7px;
}
QScrollArea { background: transparent; border: none; }
QScrollBar:vertical { background: #0d1b29; width: 9px; margin: 3px; }
QScrollBar::handle:vertical { background: #36566a; border-radius: 4px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QPushButton {
    color: #e0edf4;
    background: #192b3b;
    border: 1px solid #30485a;
    border-radius: 9px;
    padding: 7px 12px;
}
QPushButton:hover { background: #234155; border-color: #477487; }
QPushButton:disabled { color: #6c7d89; background: #17232d; border-color: #26323c; }
QLabel#extensionSectionHeading {
    color: #eef7fb; font-size: 17px; font-weight: 700; padding: 4px 2px;
}
QLabel#extensionCount { color: #79d5df; font-size: 22px; font-weight: 700; }
QLabel#extensionTrustNote {
    color: #a8bac7; background: #142637; border: 1px solid #2a4559;
    border-radius: 9px; padding: 10px;
}

"""

_CLASSIC_SKILL_CREATOR_QSS = """
QDialog#veioSkillCreatorDialog {
    background: #0d1824; color: #e8f3fb;
}
QLabel { color: #c4d4e0; }
QLineEdit, QTextEdit {
    color: #edf6fb; background: #101f2e;
    border: 1px solid #30495d; border-radius: 9px;
    padding: 7px;
}
QLineEdit:focus, QTextEdit:focus { border-color: #53b9c6; }
QPushButton {
    color: #edfaff; background: #1a3b50;
    border: 1px solid #35677a; border-radius: 9px;
    padding: 8px 13px; min-height: 22px;
}
QPushButton:disabled { color: #708391; background: #172431; }
"""


def _is_classic_theme() -> bool:
    try:
        from luna_design import theme_name
        return theme_name() == "mono_dark"
    except Exception:
        return False


def _extensions_stylesheet(widget_name: str) -> str:
    if not _is_classic_theme():
        return ""
    return _CLASSIC_SKILL_CREATOR_QSS if widget_name == "veioSkillCreatorDialog" else _CLASSIC_EXTENSIONS_QSS


def refresh_extensions_center_theme(root) -> None:
    """Refresh open extension/skill dialogs after the application theme changes."""
    try:
        widgets = list(root.findChildren(QWidget))
        if getattr(root, "objectName", lambda: "")() in {"veioExtensionsCenter", "veioSkillCreatorDialog"}:
            widgets.insert(0, root)
        for widget in widgets:
            name = widget.objectName()
            if name in {"veioExtensionsCenter", "veioSkillCreatorDialog"}:
                widget.setStyleSheet(_extensions_stylesheet(name))
    except Exception:
        pass

def open_extensions_dialog(parent, manager, plugin_runtime=None, authorize_plugin_execution=None, embedded=False):
    """Open or embed the manager; opening it never executes a skill or plugin."""
    # ربط حارس الإضافات (نظام #25): تفعيل الحارس الافتراضي صراحةً عند تهيئة
    # مركز الإضافات قبل أي تسجيل/تثبيت. التعطيل آمن عند تعذر تحميل الحارس
    # ولا يغيّر أي سلوك قائم للمقبولة سابقًا.
    if manager is not None:
        try:
            manager.enable_default_extension_guard()
        except Exception:
            pass
    if manager is None:
        if embedded:
            unavailable = QWidget(parent)
            unavailable.setObjectName("veioExtensionsUnavailable")
            unavailable_layout = QVBoxLayout(unavailable)
            unavailable_layout.addWidget(QLabel("مدير الإضافات غير متاح في هذه النسخة؛ بقية إعدادات VEIO ستظل متاحة."))
            return unavailable
        QMessageBox.warning(parent, "مركز الإضافات", "مدير الإضافات غير متاح في هذه النسخة.")
        return None

    dialog = QWidget(parent) if embedded else QDialog(parent)
    dialog.setObjectName("veioExtensionsCenter")
    dialog.setWindowTitle(_tr("متجر الإضافات والمكونات — VEIO"))
    dialog.resize(1060, 740)
    if embedded:
        dialog.setMinimumSize(0, 0)
    else:
        dialog.setMinimumSize(820, 620)
    dialog.setLayoutDirection(Qt.RightToLeft)
    dialog.setStyleSheet(_extensions_stylesheet("veioExtensionsCenter"))
    outer = QVBoxLayout(dialog)
    outer.setContentsMargins(18, 16, 18, 14)
    outer.setSpacing(9)

    heading = QLabel("متجر الإضافات والمكونات")
    heading.setObjectName("pageTitle")
    outer.addWidget(heading)
    intro = QLabel(
        "اكتشف مهارات LUNA ومصادر الأدوات والإضافات. كل بطاقة توضح المصدر وطريقة الإضافة؛ "
        "لن يتم تثبيت أو تشغيل أي مكوّن لمجرد فتح المتجر."
    )
    intro.setWordWrap(True)
    intro.setObjectName("workspaceCardHint")
    outer.addWidget(intro)

    tabs = QTabWidget()
    tabs.setDocumentMode(True)
    outer.addWidget(tabs, 1)

    # ------------------------------ Marketplace home
    store_page = QWidget()
    store_layout = QVBoxLayout(store_page)
    store_layout.setContentsMargins(14, 12, 14, 12)
    store_layout.setSpacing(12)

    store_toolbar = QHBoxLayout()
    store_search = QLineEdit()
    store_search.setObjectName("extensionStoreSearch")
    store_search.setPlaceholderText("ابحث في الإضافات والمصادر...")
    store_search.setClearButtonEnabled(True)
    store_search.setMinimumWidth(260)
    store_category = QComboBox()
    store_category.setObjectName("extensionStoreCategory")
    store_category.addItem("كل الأنواع", "all")
    store_category.addItem("الصحة والعادات العامة", "wellness")
    store_category.addItem("المهارات", "skills")
    store_category.addItem("التسوق والمقارنة", "shopping")
    store_category.addItem("الترفيه والموسيقى", "media")
    store_category.addItem("الأتمتة وسير العمل", "automation")
    store_category.addItem("السفر والتخطيط", "travel")
    store_category.addItem("التواصل", "communication")
    store_category.addItem("التعلم والمذاكرة", "learning")
    store_category.addItem("تنظيم اليوم", "daily")
    store_category.addItem("خدمات Google", "google_workspace")
    store_category.addItem("الملاحظات", "notes")
    store_category.addItem("المال والميزانية", "finance")
    store_category.addItem("المنزل الذكي", "home")
    store_category.addItem("الطعام والوجبات", "food")
    store_category.addItem("التصميم", "design")
    store_category.addItem("التطوير والمشاريع", "development")
    store_category.addItem("البحث والويب", "web")
    store_category.addItem("قواعد البيانات", "database")
    store_category.addItem("التحكم في الكمبيوتر", "desktop")
    store_category.addItem("الإنتاجية والتقويم", "productivity")
    store_category.addItem("خوادم MCP", "mcp")
    store_category.addItem("مراجع التطوير", "reference")
    store_category.addItem("إضافات Python", "python")
    add_menu_button = QPushButton("إضافة  ▾")
    add_menu_button.setObjectName("extensionPrimaryAction")
    store_toolbar.addWidget(store_search, 1)
    store_toolbar.addWidget(store_category)
    store_toolbar.addWidget(add_menu_button)
    store_layout.addLayout(store_toolbar)

    store_scroll = QScrollArea()
    store_scroll.setWidgetResizable(True)
    store_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    store_content = QWidget()
    store_content_layout = QVBoxLayout(store_content)
    store_content_layout.setContentsMargins(2, 2, 2, 12)
    store_content_layout.setSpacing(12)
    store_section_heading = QLabel("مصادر جاهزة للاستكشاف")
    store_section_heading.setObjectName("extensionSectionHeading")
    store_content_layout.addWidget(store_section_heading)
    store_grid_host = QWidget()
    store_grid = QGridLayout(store_grid_host)
    store_grid.setContentsMargins(0, 0, 0, 0)
    store_grid.setHorizontalSpacing(12)
    store_grid.setVerticalSpacing(12)
    store_grid.setColumnStretch(0, 1)
    store_grid.setColumnStretch(1, 1)
    store_content_layout.addWidget(store_grid)
    store_empty_state = QLabel("لا توجد نتائج مطابقة. جرّب كلمة بحث أو تصنيفًا آخر.")
    store_empty_state.setAlignment(Qt.AlignCenter)
    store_empty_state.setObjectName("workspaceCardHint")
    store_empty_state.setMinimumHeight(90)
    store_empty_state.hide()
    store_content_layout.addWidget(store_empty_state)
    store_content_layout.addStretch(1)
    store_scroll.setWidget(store_content)
    store_layout.addWidget(store_scroll, 1)
    tabs.addTab(store_page, "المتجر")

    # ------------------------------ Installed overview
    installed_page = QWidget()
    installed_layout = QVBoxLayout(installed_page)
    installed_layout.setContentsMargins(14, 12, 14, 12)
    installed_heading = QLabel("الإضافات المثبتة على جهازك")
    installed_heading.setObjectName("extensionSectionHeading")
    installed_layout.addWidget(installed_heading)
    installed_hint = QLabel("من هنا تراجع ما أضفته إلى VEIO وتنتقل إلى صفحة إدارة كل نوع.")
    installed_hint.setObjectName("workspaceCardHint")
    installed_layout.addWidget(installed_hint)
    installed_grid = QGridLayout()
    installed_grid.setHorizontalSpacing(12)
    installed_grid.setVerticalSpacing(12)
    installed_layout.addLayout(installed_grid, 1)

    def _installed_group(title, summary, manage_label):
        group = QGroupBox(title)
        group_layout = QVBoxLayout(group)
        count_label = QLabel("0")
        count_label.setObjectName("extensionCount")
        group_layout.addWidget(count_label)
        summary_label = QLabel(summary)
        summary_label.setObjectName("workspaceCardHint")
        summary_label.setWordWrap(True)
        group_layout.addWidget(summary_label)
        list_widget = QListWidget()
        list_widget.setMinimumHeight(150)
        group_layout.addWidget(list_widget, 1)
        manage_button = QPushButton(manage_label)
        manage_button.setObjectName("extensionSecondaryAction")
        group_layout.addWidget(manage_button)
        return group, count_label, summary_label, list_widget, manage_button

    skills_installed_group = _installed_group("مهارات LUNA", "تعليمات ومهارات متاحة للمحادثة والمهام.", "إدارة المهارات")
    mcp_installed_group = _installed_group("خوادم MCP", "خوادم خارجية محفوظة في إعدادات التكاملات.", "إدارة خوادم MCP")
    python_installed_group = _installed_group("إضافات Python", "إضافات محلية؛ تشغيلها يحتاج Eryx وموافقة منفصلة.", "إدارة إضافات Python")
    native_integrations_group = _installed_group(
        "التكاملات الأصلية ومحركات VEIO",
        "GitHub وGoogle Calendar والمتصفح وفاحص Windows ومحركات القدرات المدمجة.",
        "تحديث الحالة",
    )
    installed_grid.addWidget(skills_installed_group[0], 0, 0)
    installed_grid.addWidget(mcp_installed_group[0], 0, 1)
    installed_grid.addWidget(python_installed_group[0], 1, 0, 1, 2)
    installed_grid.addWidget(native_integrations_group[0], 2, 0, 1, 2)
    installed_layout.addStretch(1)
    tabs.addTab(installed_page, "المثبتة")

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
    create_skill_button = QPushButton("إنشاء مهارة محلية")
    create_skill_button.setCursor(Qt.PointingHandCursor)
    create_skill_button.setToolTip("أنشئ مسودة SKILL.md، أضف حالات تقييم، وافحصها قبل النشر.")
    source_row.addWidget(preview_button)
    source_row.addWidget(create_skill_button)
    source_row.addStretch()
    source_layout.addLayout(source_row)

    local_import_row = QHBoxLayout()
    local_import_label = QLabel("أو استورد مهارة من جهازك:")
    local_import_label.setObjectName("workspaceCardHint")
    browse_skill_zip_button = QPushButton("اختيار ملف ZIP")
    browse_skill_zip_button.setObjectName("extensionSecondaryAction")
    browse_skill_folder_button = QPushButton("مجلد Skill")
    browse_skill_folder_button.setObjectName("extensionSecondaryAction")
    browse_skill_manifest_button = QPushButton("ملف SKILL.md")
    browse_skill_manifest_button.setObjectName("extensionSecondaryAction")
    browse_claude_plugin_button = QPushButton("Claude Plugin ZIP")
    browse_claude_plugin_button.setObjectName("extensionSecondaryAction")
    browse_claude_plugin_folder_button = QPushButton("مجلد Claude Plugin")
    browse_claude_plugin_folder_button.setObjectName("extensionSecondaryAction")
    local_import_row.addWidget(local_import_label)
    local_import_row.addWidget(browse_skill_zip_button)
    local_import_row.addWidget(browse_skill_folder_button)
    local_import_row.addWidget(browse_skill_manifest_button)
    local_import_row.addWidget(browse_claude_plugin_button)
    local_import_row.addWidget(browse_claude_plugin_folder_button)
    local_import_row.addStretch()
    source_layout.addLayout(local_import_row)

    claude_github_row = QHBoxLayout()
    claude_plugin_github_input = QLineEdit()
    claude_plugin_github_input.setPlaceholderText(
        "رابط مجلد Claude Plugin على GitHub — /tree/main/plugins/plugin-name"
    )
    claude_plugin_github_button = QPushButton("فحص واستيراد من GitHub")
    claude_plugin_github_button.setObjectName("extensionSecondaryAction")
    claude_github_row.addWidget(claude_plugin_github_input, 1)
    claude_github_row.addWidget(claude_plugin_github_button)
    source_layout.addLayout(claude_github_row)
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
        "wellness": "صحة ورفاه",
        "finance": "المال والميزانية",
        "communication": "التواصل والبريد",
        "travel": "السفر والرحلات",
        "shopping": "المشتريات ومقارنة المنتجات",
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

    # ------------------------------ Live MCP repository discovery
    mcp_catalog_page = QWidget()
    mcp_catalog_layout = QVBoxLayout(mcp_catalog_page)
    mcp_catalog_intro = QLabel(
        "ابحث في مستودعات GitHub عن خوادم MCP الحقيقية. النتائج مرتبة بالشعبية العامة، "
        "وليست توصية أمنية أو ضمان توافق. افتح README والترخيص وطريقة النقل والمصادقة قبل الربط."
    )
    mcp_catalog_intro.setWordWrap(True)
    mcp_catalog_intro.setObjectName("workspaceCardHint")
    mcp_catalog_layout.addWidget(mcp_catalog_intro)
    mcp_catalog_search_row = QHBoxLayout()
    mcp_catalog_query = QLineEdit()
    mcp_catalog_query.setPlaceholderText("مثال: Slack، Figma، database، browser، email...")
    search_mcp_catalog_button = QPushButton("بحث عن خوادم MCP")
    mcp_catalog_search_row.addWidget(mcp_catalog_query, 1)
    mcp_catalog_search_row.addWidget(search_mcp_catalog_button)
    mcp_catalog_layout.addLayout(mcp_catalog_search_row)
    mcp_repository_list = QListWidget()
    mcp_repository_list.setMinimumHeight(250)
    mcp_catalog_layout.addWidget(QLabel("مستودعات MCP التي عُثر عليها"))
    mcp_catalog_layout.addWidget(mcp_repository_list, 1)
    mcp_catalog_actions = QHBoxLayout()
    open_mcp_repository_button = QPushButton("فتح المستودع وقراءة README")
    open_mcp_repository_button.setObjectName("extensionSecondaryAction")
    open_mcp_repository_button.setEnabled(False)
    prepare_mcp_repository_button = QPushButton("تجهيز نموذج ربط يدوي")
    prepare_mcp_repository_button.setObjectName("extensionPrimaryAction")
    prepare_mcp_repository_button.setEnabled(False)
    mcp_catalog_actions.addWidget(open_mcp_repository_button)
    mcp_catalog_actions.addWidget(prepare_mcp_repository_button)
    mcp_catalog_layout.addLayout(mcp_catalog_actions)
    mcp_catalog_status = QLabel(
        "البحث يقرأ بيانات GitHub العامة فقط. لن يتم تثبيت خادم أو الاتصال به تلقائيًا."
    )
    mcp_catalog_status.setWordWrap(True)
    mcp_catalog_status.setObjectName("workspaceCardHint")
    mcp_catalog_layout.addWidget(mcp_catalog_status)
    tabs.addTab(mcp_catalog_page, "اكتشف خوادم MCP")

    # ------------------------------ Python plugins (experimental WASM only)
    plugins_page = QWidget()
    plugins_layout = QVBoxLayout(plugins_page)
    plugin_intro = QLabel(
        "إضافات Python هنا غير موثوقة. يتم فحصها ثم نسخ ملفي manifest وplugin.py فقط. "
        "التشغيل اختياري داخل WebAssembly بلا ملفات مضيف أو شبكة أو مفاتيح أو أدوات VEIO، "
        "وبموافقة منفصلة لكل نسخة كود ومدخلات. لا يوجد fallback لتشغيل Python محليًا."
    )
    plugin_intro.setWordWrap(True)
    plugin_intro.setObjectName("workspaceCardHint")
    plugins_layout.addWidget(plugin_intro)

    signed_plugin_row = QHBoxLayout()
    signed_import_plugin_button = QPushButton("استيراد حزمة ZIP موقّعة من GitHub")
    signature_runtime_available = False
    try:
        from loky_plugin_signatures import SigstorePluginVerifier
        signature_runtime_available = SigstorePluginVerifier.is_available()
    except Exception:
        signature_runtime_available = False
    signed_import_plugin_button.setEnabled(
        plugin_runtime is not None and signature_runtime_available
    )
    if not signature_runtime_available:
        signed_import_plugin_button.setToolTip(
            "ثبّت الاعتماد الاختياري من requirements-plugin-verification.txt لتفعيل التحقق."
        )
    signed_plugin_row.addWidget(signed_import_plugin_button)
    signed_plugin_status = QLabel(
        "التحقق بـSigstore متاح."
        if signature_runtime_available
        else "الاستيراد الموقّع متوقف حتى تثبيت Sigstore الاختياري."
    )
    signed_plugin_status.setObjectName("workspaceCardHint")
    signed_plugin_row.addWidget(signed_plugin_status, 1)
    plugins_layout.addLayout(signed_plugin_row)

    plugin_source_group = QGroupBox("استيراد إضافة Python محلية")
    plugin_source_layout = QVBoxLayout(plugin_source_group)
    plugin_path_row = QHBoxLayout()
    plugin_source_path = QLineEdit()
    plugin_source_path.setPlaceholderText("اختر مجلدًا يحتوي veio-plugin.json وplugin.py فقط")
    browse_plugin_button = QPushButton("اختيار مجلد")
    plugin_path_row.addWidget(plugin_source_path, 1)
    plugin_path_row.addWidget(browse_plugin_button)
    plugin_source_layout.addLayout(plugin_path_row)
    plugin_action_row = QHBoxLayout()
    preview_plugin_button = QPushButton("فحص ومعاينة")
    install_plugin_button = QPushButton("تثبيت الإضافة")
    install_plugin_button.setEnabled(False)
    refresh_plugins_button = QPushButton("تحديث القائمة")
    plugin_action_row.addWidget(preview_plugin_button)
    plugin_action_row.addWidget(install_plugin_button)
    plugin_action_row.addWidget(refresh_plugins_button)
    plugin_source_layout.addLayout(plugin_action_row)
    plugin_preview_text = QTextEdit()
    plugin_preview_text.setReadOnly(True)
    plugin_preview_text.setPlaceholderText("ستظهر بيانات الإضافة ومعاينة كودها هنا. لن يتم تشغيل الكود أثناء الفحص.")
    plugin_preview_text.setMinimumHeight(120)
    plugin_source_layout.addWidget(plugin_preview_text)
    plugins_layout.addWidget(plugin_source_group)

    installed_plugins_group = QGroupBox("إضافات Python المثبتة")
    installed_plugins_layout = QVBoxLayout(installed_plugins_group)
    installed_plugins_list = QListWidget()
    installed_plugins_list.setMinimumHeight(110)
    installed_plugins_layout.addWidget(installed_plugins_list)
    plugin_management_row = QHBoxLayout()
    remove_plugin_button = QPushButton("إزالة الإضافة المحددة")
    run_plugin_button = QPushButton("تشغيل بموافقة منفصلة")
    run_plugin_button.setEnabled(False)
    plugin_management_row.addWidget(run_plugin_button)
    plugin_management_row.addWidget(remove_plugin_button)
    plugin_management_row.addStretch()
    installed_plugins_layout.addLayout(plugin_management_row)
    plugin_runtime_status = QLabel()
    plugin_runtime_status.setWordWrap(True)
    plugin_runtime_status.setObjectName("workspaceCardHint")
    installed_plugins_layout.addWidget(plugin_runtime_status)
    plugins_layout.addWidget(installed_plugins_group, 1)

    plugin_input_group = QGroupBox("مدخلات التشغيل — JSON فقط")
    plugin_input_layout = QVBoxLayout(plugin_input_group)
    plugin_input_text = QTextEdit()
    plugin_input_text.setPlainText("{}")
    plugin_input_text.setMaximumHeight(90)
    plugin_input_layout.addWidget(plugin_input_text)
    plugin_output_text = QTextEdit()
    plugin_output_text.setReadOnly(True)
    plugin_output_text.setPlaceholderText("نتيجة الإضافة أو سبب الرفض سيظهر هنا.")
    plugin_output_text.setMaximumHeight(120)
    plugin_input_layout.addWidget(plugin_output_text)
    plugins_layout.addWidget(plugin_input_group)
    tabs.addTab(plugins_page, "إضافات Python")
    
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
    oauth_enabled_checkbox = QCheckBox("استخدم OAuth 2.1 + PKCE بدل مفتاح API")
    oauth_client_id_env = QLineEdit()
    oauth_client_id_env.setPlaceholderText("VEIO_SERVICE_OAUTH_CLIENT_ID")
    oauth_client_secret_env = QLineEdit()
    oauth_client_secret_env.setPlaceholderText("VEIO_SERVICE_OAUTH_CLIENT_SECRET")
    oauth_scope = QLineEdit()
    oauth_scope.setPlaceholderText("scope:read scope:history")
    oauth_auth_method = QComboBox()
    oauth_auth_method.addItem("Public client — none", "none")
    oauth_auth_method.addItem("Confidential client — client_secret_post", "client_secret_post")
    oauth_auth_method.addItem("Confidential client — client_secret_basic", "client_secret_basic")
    mcp_form.addRow("المعرّف", server_name)
    mcp_form.addRow("الاسم", server_label)
    mcp_form.addRow("عنوان MCP", server_url)
    mcp_form.addRow("اسم متغير المفتاح", key_env)
    mcp_form.addRow("ترويسة المفتاح", key_header)
    mcp_form.addRow("بادئة المفتاح", key_prefix)
    mcp_form.addRow(oauth_enabled_checkbox)
    mcp_form.addRow("متغير OAuth Client ID", oauth_client_id_env)
    mcp_form.addRow("متغير OAuth Client Secret", oauth_client_secret_env)
    mcp_form.addRow("طريقة مصادقة Token", oauth_auth_method)
    mcp_form.addRow("OAuth Scopes", oauth_scope)
    mcp_layout.addWidget(mcp_form_group)

    mcp_actions = QHBoxLayout()
    add_mcp_button = QPushButton("إضافة الخادم")
    refresh_mcp_button = QPushButton("تحديث القائمة")
    mcp_actions.addWidget(add_mcp_button)
    mcp_actions.addWidget(refresh_mcp_button)
    mcp_actions.addStretch()
    mcp_layout.addLayout(mcp_actions)

    mcp_oauth_actions = QHBoxLayout()
    connect_mcp_oauth_button = QPushButton("تسجيل الدخول / الاتصال")
    disconnect_mcp_oauth_button = QPushButton("فصل جلسة OAuth")
    connect_mcp_oauth_button.setEnabled(False)
    disconnect_mcp_oauth_button.setEnabled(False)
    mcp_oauth_actions.addWidget(connect_mcp_oauth_button)
    mcp_oauth_actions.addWidget(disconnect_mcp_oauth_button)
    mcp_layout.addLayout(mcp_oauth_actions)

    mcp_servers = QListWidget()
    mcp_layout.addWidget(mcp_servers, 1)
    remove_mcp_button = QPushButton("إزالة الخادم المحدد")
    mcp_layout.addWidget(remove_mcp_button)
    tabs.addTab(mcp_page, "خوادم MCP")

    store_card_rows = []
    pending_preview = {"value": None, "closed": False}
    workers = []
    bridges = []
    installed_cache = {}
    pending_plugin_preview = {"value": None, "closed": False}
    installed_plugin_cache = {}
    def mark_bridges_closed(_result):
        pending_preview["closed"] = True
        pending_plugin_preview["closed"] = True
        for bridge in bridges:
            bridge.closed = True
    if embedded:
        dialog.destroyed.connect(mark_bridges_closed)
    else:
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
        update_skill_button.setEnabled(selected and managed and data.get("can_update", True))
        remove_skill_button.setEnabled(selected and managed)
        rate_skill_button.setEnabled(selected)

    def refresh_skills():
        skills_list.clear()
        installed_cache.clear()
        try:
            rows = manager.list_installed_skills()
        except Exception as exc:
            preview_text.setPlainText(_tr("تعذر تحديث قائمة المهارات: " + str(exc)[:500]))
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

    def open_local_skill_creator():
        """Open the VEIO-native skill authoring workbench; no script is executed."""
        editor = QDialog(dialog)
        editor.setObjectName("veioSkillCreatorDialog")
        editor.setWindowTitle(_tr("إنشاء مهارة جديدة — VEIO"))
        editor.setLayoutDirection(Qt.RightToLeft)
        editor.resize(760, 780)
        editor.setMinimumSize(620, 620)
        editor.setStyleSheet(_extensions_stylesheet("veioSkillCreatorDialog"))
        layout = QVBoxLayout(editor)
        intro = QLabel(
            "اكتب تعليمات المهارة، ثم أنشئ مسودة غير مفعّلة. "
            "أضف حالات تقييم واختبرها وراجع تقرير الأمان قبل النشر."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        form = QFormLayout()
        name_input = QLineEdit()
        name_input.setPlaceholderText("مثال: invoice-review")
        description_input = QLineEdit()
        description_input.setMaxLength(1024)
        description_input.setPlaceholderText("متى ينبغي للونا استخدام هذه المهارة؟")
        license_input = QLineEdit("Internal")
        compatibility_input = QLineEdit()
        compatibility_input.setPlaceholderText("اختياري: Windows 10/11 أو برامج محددة")
        instructions_input = QTextEdit()
        instructions_input.setMinimumHeight(180)
        instructions_input.setPlaceholderText(
            "اكتب خطوات العمل، المدخلات المطلوبة، وطريقة التحقق من النتيجة..."
        )
        form.addRow("اسم المهارة (kebab-case):", name_input)
        form.addRow("الوصف:", description_input)
        form.addRow("الترخيص:", license_input)
        form.addRow("التوافق:", compatibility_input)
        form.addRow("تعليمات المهارة:", instructions_input)
        layout.addLayout(form)

        evals_label = QLabel(
            "حالات التقييم الاختيارية (JSON). اتركها فارغة لإنشاء المسودة أولًا."
        )
        layout.addWidget(evals_label)
        evals_input = QTextEdit()
        evals_input.setMinimumHeight(115)
        evals_input.setPlaceholderText(
            '{\n'
            '  "skill_name": "invoice-review",\n'
            '  "evals": [\n'
            '    {"id": 1, "prompt": "راجع الفاتورة", '
            '"expected_output": "ملخص موثق", "files": [], '
            '"expectations": ["تحقق من الإجمالي"]}\n'
            '  ]\n'
            '}'
        )
        layout.addWidget(evals_input)

        report = QTextEdit()
        report.setReadOnly(True)
        report.setMinimumHeight(125)
        report.setPlaceholderText("سيظهر هنا تقرير التحقق الأمني وحالات التقييم.")
        layout.addWidget(report, 1)
        status = QLabel("لا توجد مسودة بعد.")
        status.setWordWrap(True)
        layout.addWidget(status)

        actions = QHBoxLayout()
        create_button = QPushButton("إنشاء مسودة")
        save_evals_button = QPushButton("حفظ حالات التقييم")
        validate_button = QPushButton("فحص المسودة")
        publish_button = QPushButton("نشر للونا بعد التأكيد")
        package_button = QPushButton("تصدير .skill")
        close_button = QPushButton("إغلاق")
        for control in (save_evals_button, validate_button, publish_button, package_button):
            control.setEnabled(False)
        actions.addWidget(create_button)
        actions.addWidget(save_evals_button)
        actions.addWidget(validate_button)
        actions.addWidget(publish_button)
        actions.addWidget(package_button)
        actions.addWidget(close_button)
        layout.addLayout(actions)

        state = {"draft": False, "validation": None, "closed": False}

        def run_operation(operation: str, args: tuple, on_success):
            worker = _ExtensionOperationWorker(
                manager, operation, args, parent=dialog
            )
            _ACTIVE_EXTENSION_WORKERS.add(worker)

            def succeeded(result):
                if not state["closed"]:
                    on_success(result)

            def failed(message):
                if not state["closed"]:
                    create_button.setEnabled(not state["draft"])
                    save_evals_button.setEnabled(bool(state["draft"]))
                    validate_button.setEnabled(bool(state["draft"]))
                    current = state.get("validation") or {}
                    publish_button.setEnabled(bool(current.get("publishable")))
                    package_button.setEnabled(bool(current.get("publishable")))
                    status.setText(_tr("فشل الإجراء: " + str(message)[:900]))
                    QMessageBox.warning(editor, "مهارات VEIO", str(message)[:1400])

            worker.result_ready.connect(succeeded)
            worker.failed.connect(failed)
            worker.finished.connect(
                lambda active=worker: _ACTIVE_EXTENSION_WORKERS.discard(active)
            )
            worker.start()

        def current_name():
            return name_input.text().strip().lower()

        def read_evals():
            raw = evals_input.toPlainText().strip()
            if not raw:
                return None
            try:
                value = json.loads(raw)
            except (TypeError, ValueError):
                raise ValueError("ملف التقييم يجب أن يكون JSON صالحًا.") from None
            if not isinstance(value, dict):
                raise ValueError("بيانات التقييم يجب أن تكون كائن JSON.")
            if not value.get("skill_name"):
                value["skill_name"] = current_name()
            return value

        def draft_created(result):
            state["draft"] = True
            state["validation"] = None
            name_input.setEnabled(False)
            create_button.setEnabled(False)
            save_evals_button.setEnabled(True)
            validate_button.setEnabled(True)
            status.setText(
                f"أُنشئت مسودة {result.get('name')} داخل .drafts؛ لم يتم تثبيتها أو تفعيلها."
            )
            report.setPlainText(json.dumps(result, ensure_ascii=False, indent=2))

        def create_draft():
            if state["draft"]:
                return
            try:
                evals = read_evals()
            except ValueError as exc:
                QMessageBox.warning(editor, "بيانات التقييم", str(exc))
                return
            values = (
                current_name(),
                description_input.text().strip(),
                instructions_input.toPlainText(),
                license_input.text().strip(),
                compatibility_input.text().strip(),
                evals,
            )
            create_button.setEnabled(False)
            status.setText(_tr("جارٍ إنشاء المسودة وفحص بنية البيانات..."))
            run_operation("create_skill_draft", values, draft_created)

        def evals_saved(result):
            state["validation"] = None
            publish_button.setEnabled(False)
            package_button.setEnabled(False)
            status.setText(_tr(f"تم حفظ {result.get('eval_count', 0)} حالة تقييم."))
            report.setPlainText(json.dumps(result, ensure_ascii=False, indent=2))

        def save_evals():
            if not state["draft"]:
                return
            try:
                data = read_evals()
                if data is None:
                    QMessageBox.information(editor, "حالات التقييم", "أضف JSON لحالات التقييم أولًا.")
                    return
            except ValueError as exc:
                QMessageBox.warning(editor, "بيانات التقييم", str(exc))
                return
            save_evals_button.setEnabled(False)
            run_operation(
                "update_skill_draft_evals",
                (current_name(), data),
                lambda result: (evals_saved(result), save_evals_button.setEnabled(True)),
            )

        def validation_ready(result):
            state["validation"] = result
            publish_button.setEnabled(bool(result.get("publishable")))
            package_button.setEnabled(bool(result.get("publishable")))
            manual = bool(result.get("requires_manual_review"))
            evaluation = "جاهزة" if result.get("evaluation_ready") else "تحتاج حالتين على الأقل"
            status.setText(
                f"الفحص: {'قابل للنشر بعد المراجعة' if result.get('publishable') else 'موقوف'}"
                f" · التقييمات: {evaluation}"
                f" · مراجعة بشرية إضافية: {'نعم' if manual else 'لا'}"
            )
            report.setPlainText(json.dumps(result, ensure_ascii=False, indent=2))

        def validate_draft():
            if not state["draft"]:
                return
            validate_button.setEnabled(False)
            status.setText(_tr("جارٍ التحقق من SKILL.md والملفات وحالات التقييم..."))
            run_operation(
                "validate_skill_draft",
                (current_name(),),
                lambda result: (validation_ready(result), validate_button.setEnabled(True)),
            )

        def publish_draft():
            validation = state.get("validation") or {}
            if not validation.get("publishable"):
                QMessageBox.warning(editor, "تعذر النشر", "افحص المسودة واجعلها قابلة للنشر أولًا.")
                return
            answer = QMessageBox.question(
                editor,
                "تأكيد نشر المهارة",
                "سيتم نقل المسودة إلى قائمة مهارات LUNA. لن يتم تشغيل سكريبتاتها تلقائيًا. هل تراجعها وتوافق على نشرها؟",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return
            high_review = bool(validation.get("requires_manual_review"))
            confirmed_high = False
            if high_review:
                answer = QMessageBox.warning(
                    editor,
                    "مراجعة أمان إضافية",
                    "الفحص يتطلب مراجعة بشرية إضافية، وقد يتضمن ملفات مرجعية ثنائية لا يفحصها محلل النص. راجع كل الملفات ومصادرها قبل النشر. هل تؤكد أنك راجعتها يدويًا؟",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                )
                if answer != QMessageBox.Yes:
                    return
                confirmed_high = True
            publish_button.setEnabled(False)
            run_operation(
                "publish_skill_draft",
                (current_name(), True, confirmed_high),
                lambda result: (
                    status.setText(_tr("تم نشر المهارة: " + str(result.get("name", "")))),
                    report.setPlainText(json.dumps(result, ensure_ascii=False, indent=2)),
                    refresh_skills(),
                ),
            )

        def package_draft():
            validation = state.get("validation") or {}
            if not validation.get("publishable"):
                QMessageBox.warning(editor, "تعذر التصدير", "افحص المسودة واجعلها قابلة للتغليف أولًا.")
                return
            output_dir = QFileDialog.getExistingDirectory(
                editor, "اختر مجلد حفظ حزمة المهارة", ""
            )
            if not output_dir:
                return
            package_button.setEnabled(False)
            run_operation(
                "package_skill_draft",
                (current_name(), output_dir),
                lambda result: (
                    status.setText(_tr("تم إنشاء الحزمة: " + str(result.get("package_path", "")))),
                    report.setPlainText(json.dumps(result, ensure_ascii=False, indent=2)),
                    package_button.setEnabled(True),
                ),
            )

        create_button.clicked.connect(create_draft)
        save_evals_button.clicked.connect(save_evals)
        validate_button.clicked.connect(validate_draft)
        publish_button.clicked.connect(publish_draft)
        package_button.clicked.connect(package_draft)
        close_button.clicked.connect(editor.accept)
        editor.finished.connect(lambda _result: state.__setitem__("closed", True))
        editor.exec()

    create_skill_button.clicked.connect(open_local_skill_creator)

    def _plugin_runtime_is_available():
        if plugin_runtime is None:
            return False
        try:
            return bool(plugin_runtime.runtime_available())
        except Exception:
            return False

    def selected_plugin_id():
        item = installed_plugins_list.currentItem()
        return item.data(Qt.UserRole) if item else None

    def refresh_plugins():
        installed_plugins_list.clear()
        installed_plugin_cache.clear()
        if plugin_runtime is None:
            plugin_runtime_status.setText(_tr("محرك إضافات Python غير متاح في هذه النسخة."))
            run_plugin_button.setEnabled(False)
            install_plugin_button.setEnabled(False)
            return
        try:
            rows = plugin_runtime.list_plugins()
        except Exception as exc:
            plugin_runtime_status.setText(_tr("تعذر قراءة إضافات Python: " + str(exc)[:500]))
            run_plugin_button.setEnabled(False)
            return
        for row in rows:
            plugin_id = str(row.get("id", ""))
            if not plugin_id:
                continue
            installed_plugin_cache[plugin_id] = row
            item = QListWidgetItem(
                f"{row.get('name')} — {plugin_id} · v{row.get('version')}\n"
                f"SHA-256: {str(row.get('source_sha256', ''))[:16]}…"
            )
            item.setData(Qt.UserRole, plugin_id)
            installed_plugins_list.addItem(item)
        available = _plugin_runtime_is_available()
        plugin_runtime_status.setText(
            "محرك Eryx/WebAssembly متاح. التشغيل ما زال تجريبيًا ومحدودًا بلا صلاحيات مضيف."
            if available else
            "محرك Eryx/WebAssembly غير مثبت أو غير متوافق. الفحص والتثبيت المحلي متاحان، "
            "لكن التشغيل معطّل. الاعتماد اختياري لـWindows x64 وPython 3.12+."
        )
        run_plugin_button.setEnabled(bool(selected_plugin_id()) and available and callable(authorize_plugin_execution))

    def browse_plugin_directory():
        folder = QFileDialog.getExistingDirectory(dialog, "اختيار مجلد إضافة Python")
        if folder:
            plugin_source_path.setText(folder)
            pending_plugin_preview["value"] = None
            install_plugin_button.setEnabled(False)

    def preview_plugin_package():
        folder = plugin_source_path.text().strip()
        if not folder:
            QMessageBox.information(dialog, "إضافة Python", "اختر مجلد الإضافة أولًا.")
            return
        if plugin_runtime is None:
            QMessageBox.warning(dialog, "إضافة Python", "محرك إدارة الإضافات غير متاح.")
            return
        pending_plugin_preview["value"] = None
        install_plugin_button.setEnabled(False)
        preview_plugin_button.setEnabled(False)
        plugin_preview_text.setPlainText(_tr("جارٍ فحص manifest وكود الإضافة..."))
        try:
            info = plugin_runtime.preview_plugin_directory(folder)
            pending_plugin_preview["value"] = info
            summary = (
                f"الاسم: {info['name']}\n"
                f"المعرّف: {info['id']}\n"
                f"الإصدار: {info['version']} · API: {info['api_version']}\n"
                f"الصلاحيات المطلوبة: {info['capabilities']}\n"
                f"بصمة الكود SHA-256: {info['source_sha256']}\n"
                "الصلاحيات المتاحة فعليًا في v1: لا ملفات مضيف، لا شبكة، لا متغيرات بيئة، "
                "لا MCP، لا callbacks، لا shell.\n\n"
                "معاينة الكود غير المنفذ (حتى 8000 حرف):\n"
                f"{info['source_preview']}"
            )
            if info.get("source_preview_truncated"):
                summary += "\n[المعاينة مقتطعة؛ تمت مراجعة الحجم والبصمة فقط.]"
            source_preview = str(info.get("source_preview") or "")
            preview_marker = "معاينة الكود غير المنفذ (حتى 8000 حرف):"
            preview_prefix, separator, _ = summary.partition(preview_marker)
            if separator:
                rendered_prefix = _tr(preview_prefix + preview_marker + "\n")
                truncation_note = _tr("[المعاينة مقتطعة؛ تمت مراجعة الحجم والبصمة فقط.]") if info.get("source_preview_truncated") else ""
                plugin_preview_text.setPlainText(rendered_prefix + source_preview + ("\n" + truncation_note if truncation_note else ""))
            else:
                # If the expected metadata/code separator is absent, preserve the
                # entire source preview verbatim rather than translating unknown data.
                plugin_preview_text.setPlainText(summary)
            install_plugin_button.setEnabled(True)
        except Exception as exc:
            plugin_preview_text.setPlainText(_tr("تم رفض الحزمة أو تعذر فحصها:\n" + str(exc)[:1000]))
        finally:
            preview_plugin_button.setEnabled(True)

    def install_plugin_package():
        preview = pending_plugin_preview.get("value")
        if not isinstance(preview, dict) or plugin_runtime is None:
            return
        answer = QMessageBox.warning(
            dialog,
            "تأكيد تثبيت إضافة غير موثوقة",
            f"تثبيت {preview['name']} ({preview['id']}) الإصدار {preview['version']}؟\n\n"
            f"بصمة الكود: {preview['source_sha256']}\n"
            "التثبيت ينسخ ملفي manifest وplugin.py فقط ولا يشغّل أي كود. "
            "فحص المصدر لا يضمن خلوه من السلوك الضار.",
            QMessageBox.Yes | QMessageBox.Cancel,
            QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        try:
            result = plugin_runtime.install_plugin_directory(
                plugin_source_path.text().strip(),
                expected_source_sha256=preview["source_sha256"],
            )
            pending_plugin_preview["value"] = None
            install_plugin_button.setEnabled(False)
            refresh_plugins()
            plugin_output_text.setPlainText(_tr(
                f"تم تثبيت {result['name']} بنجاح. لم يتم تشغيل الإضافة."
            ))
        except Exception as exc:
            plugin_output_text.setPlainText(_tr("تعذر تثبيت الإضافة:\n" + str(exc)[:1000]))

    def show_selected_plugin_source():
        plugin_id = selected_plugin_id()
        row = installed_plugin_cache.get(plugin_id, {})
        if not plugin_id or plugin_runtime is None:
            run_plugin_button.setEnabled(False)
            remove_plugin_button.setEnabled(False)
            return
        try:
            source = plugin_runtime.read_plugin_source(plugin_id)
            plugin_preview_text.setPlainText(
                _tr(
                    f"الإضافة المثبتة: {row.get('name')} ({plugin_id})\n"
                    f"الإصدار: {row.get('version')}\n"
                    f"بصمة المصدر: {row.get('source_sha256')}\n\n"
                    "معاينة كود غير منفذ:\n"
                ) + source
            )
        except Exception as exc:
            plugin_preview_text.setPlainText(_tr("تعذر قراءة معاينة الإضافة: " + str(exc)[:700]))
        remove_plugin_button.setEnabled(True)
        run_plugin_button.setEnabled(
            _plugin_runtime_is_available() and callable(authorize_plugin_execution)
        )

    def remove_selected_plugin():
        plugin_id = selected_plugin_id()
        if not plugin_id or plugin_runtime is None:
            return
        answer = QMessageBox.question(
            dialog,
            "إزالة إضافة Python",
            f"إزالة {plugin_id} من مساحة إضافات المستخدم؟",
            QMessageBox.Yes | QMessageBox.Cancel,
            QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        try:
            plugin_runtime.remove_plugin(plugin_id)
            refresh_plugins()
            plugin_preview_text.clear()
            plugin_output_text.setPlainText(_tr(f"تمت إزالة {plugin_id}."))
        except Exception as exc:
            QMessageBox.critical(dialog, "تعذر إزالة الإضافة", str(exc)[:800])

    def run_selected_plugin():
        plugin_id = selected_plugin_id()
        if not plugin_id or plugin_runtime is None:
            return
        if not _plugin_runtime_is_available():
            QMessageBox.warning(
                dialog, "محرك التشغيل غير متاح",
                "ثبت الاعتماد الاختياري المتوافق مع Windows x64 وPython 3.12+ أولًا. "
                "لن يتم تشغيل كود الإضافة محليًا كبديل.",
            )
            return
        if not callable(authorize_plugin_execution):
            QMessageBox.warning(dialog, "بوابة الأمان غير متاحة", "لا توجد موافقات مركزية؛ تم تعطيل التنفيذ.")
            return
        try:
            payload = json.loads(plugin_input_text.toPlainText() or "{}")
        except (ValueError, TypeError):
            QMessageBox.warning(dialog, "مدخلات غير صالحة", "أدخل كائن JSON صالحًا.")
            return
        if not isinstance(payload, dict):
            QMessageBox.warning(dialog, "مدخلات غير صالحة", "يجب أن تكون المدخلات كائن JSON يبدأ بـ {}.")
            return
        try:
            request = plugin_runtime.prepare_execution_request(plugin_id, payload)
        except Exception as exc:
            QMessageBox.warning(dialog, "تعذر تجهيز التشغيل", str(exc)[:900])
            return
        authorize = authorize_plugin_execution(request, dialog)
        if not callable(authorize):
            plugin_output_text.setPlainText(_tr("لم تتم الموافقة. لم يتم تشغيل الإضافة."))
            return

        run_plugin_button.setEnabled(False)
        remove_plugin_button.setEnabled(False)
        plugin_output_text.setPlainText(_tr("جارٍ تشغيل الإضافة داخل WebAssembly بحدود الموارد..."))
        worker = _PluginExecutionWorker(plugin_runtime, plugin_id, payload, authorize)
        bridge = _PreviewBridge(dialog)
        bridges.append(bridge)
        workers.append(worker)

        def succeeded(result):
            if pending_plugin_preview.get("closed"):
                return
            plugin_output_text.setPlainText(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
            refresh_plugins()

        def failed(message):
            if pending_plugin_preview.get("closed"):
                return
            plugin_output_text.setPlainText(_tr("فشل التنفيذ أو رُفض بواسطة بوابة الأمان:\n" + message))
            refresh_plugins()

        bridge.ready_callback = succeeded
        bridge.failed_callback = failed
        worker.result_ready.connect(bridge.deliver_preview)
        worker.failed.connect(bridge.deliver_failure)
        _ACTIVE_EXTENSION_WORKERS.add(worker)
        worker.finished.connect(lambda worker=worker: _ACTIVE_EXTENSION_WORKERS.discard(worker))
        worker.finished.connect(lambda: workers.remove(worker) if worker in workers else None)
        worker.start()

    mcp_rows_cache = {}

    def refresh_mcp_actions():
        selected = mcp_servers.currentItem()
        name = selected.data(Qt.UserRole) if selected else None
        row = mcp_rows_cache.get(name, {})
        oauth_ready = bool(row.get("oauth_enabled"))
        connect_mcp_oauth_button.setEnabled(oauth_ready)
        disconnect_mcp_oauth_button.setEnabled(
            oauth_ready and bool(row.get("oauth_session_saved"))
        )
        if oauth_ready and not row.get("configured", True):
            connect_mcp_oauth_button.setText("أكمل إعداد بيانات OAuth")
        else:
            connect_mcp_oauth_button.setText("تسجيل الدخول / الاتصال")

    def refresh_mcp():
        mcp_servers.clear()
        mcp_rows_cache.clear()
        try:
            rows = manager.list_mcp_servers()
        except Exception as exc:
            mcp_servers.addItem("تعذر قراءة إعدادات الخوادم: " + str(exc)[:300])
            refresh_mcp_actions()
            return
        for item in rows:
            mcp_rows_cache[item.get("name")] = item
            if item.get("oauth_enabled"):
                if item.get("oauth_session_saved"):
                    configured = "جلسة OAuth محفوظة"
                elif not item.get("configured"):
                    configured = "بيانات عميل OAuth ناقصة"
                else:
                    configured = "OAuth جاهز لتسجيل الدخول"
            elif not item.get("key_env"):
                configured = "لا يحتاج مفتاحًا في VEIO"
            elif item.get("configured"):
                configured = "متغير البيئة مضبوط"
            else:
                configured = "متغير البيئة غير مضبوط"
            row = QListWidgetItem(
                f"{item.get('label')} [{item.get('name')}] — {_tr(configured)}\n{item.get('url')}"
            )
            row.setData(Qt.UserRole, item.get("name"))
            mcp_servers.addItem(row)
        refresh_mcp_actions()

    def start_skill_preview(source: str, source_kind: str):
        pending_preview["value"] = None
        install_button.setEnabled(False)
        preview_button.setEnabled(False)
        browse_skill_zip_button.setEnabled(False)
        browse_skill_folder_button.setEnabled(False)
        browse_skill_manifest_button.setEnabled(False)
        browse_claude_plugin_button.setEnabled(False)
        browse_claude_plugin_folder_button.setEnabled(False)
        claude_plugin_github_button.setEnabled(False)
        preview_text.setPlainText(_tr("جارٍ قراءة المصدر والتحقق من بنية المهارة وفحص الملفات..."))
        worker = _SkillPreviewWorker(manager, source, source_kind=source_kind)
        bridge = _PreviewBridge(dialog)
        bridges.append(bridge)
        workers.append(worker)

        def ready(preview):
            if pending_preview["closed"]:
                return
            pending_preview["value"] = preview
            language = active_language()
            label = lambda value: translate_text(value, language)
            if hasattr(preview, "skills") and hasattr(preview, "commands_converted"):
                rows = [
                    label("إضافة Claude: ") + str(preview.name),
                    label("الوصف: ") + str(preview.description),
                    label("الإصدار: ") + str(preview.version or label("غير محدد"))
                    + " · " + label("المطوّر: ") + str(preview.author or label("غير محدد")),
                    label("المصدر: ") + str(preview.source_url),
                    label("الفرع/الإصدار: ") + str(preview.revision)
                    + " · Commit: " + str(preview.commit_sha or "غير متاح"),
                    label("Skills أصلية: ") + str(sum(1 for item in preview.skills if item.source_kind == "claude_skill")),
                    label("Commands تحولت إلى إرشادات Skills: ") + str(preview.commands_converted),
                    label("Agents تحولت إلى إرشادات Skills: ") + str(preview.agents_converted),
                    "",
                    label("المهارات التي ستُضاف بعد موافقتك:"),
                ]
                for item in preview.skills:
                    rows.append(
                        f"- {item.name} [{item.source_kind}] — {item.description} "
                        f"({label('الفحص: ')}{item.audit.get('risk_level', 'unknown')})"
                    )
                rows.append("")
                if preview.mcp_servers:
                    rows.append(label("خوادم MCP التي تم التعرف عليها (معاينة فقط):"))
                    for server in preview.mcp_servers:
                        endpoint = server.get("endpoint") or (
                            label("يتطلب أمرًا محليًا") if server.get("requires_local_command")
                            else label("العنوان غير محدد")
                        )
                        env_names = ", ".join(server.get("environment_variables", [])) or label("لا توجد أسماء متغيرات")
                        rows.append(f"- {server.get('name')} · {server.get('type')} · {endpoint} · {env_names}")
                if preview.hook_events:
                    rows.append(label("Hooks المكتشفة (لن تعمل في VEIO): ") + ", ".join(preview.hook_events))
                if preview.unsupported_components:
                    rows.extend(["", label("حدود التحويل:")])
                    rows.extend(f"- {item}" for item in preview.unsupported_components)
                rows.extend([
                    "",
                    label("لن يتم تشغيل أي Hook أو أمر أو خادم MCP. تثبيت الحزمة سيضيف مهارات الإرشاد فقط."),
                ])
                risk_levels = [str(item.audit.get("risk_level", "unknown")) for item in preview.skills]
                install_allowed = bool(preview.skills) and not any(
                    level in {"critical", "unknown"} for level in risk_levels
                )
                install_button.setText(label("تثبيت المهارات المحوّلة"))
                install_button.setEnabled(install_allowed)
            else:
                source_label = (
                    f"استيراد محلي ({preview.source_kind})"
                    if preview.source_kind == "local"
                    else f"{preview.owner}/{preview.repository} @ {preview.revision}"
                )
                rows = [
                    label("المهارة: ") + str(preview.name),
                    label("الوصف: ") + str(preview.description),
                    label("المصدر: ") + source_label,
                    label("الملفات المختارة: ") + str(len(preview.files))
                    + " | " + label("الملفات المتروكة: ") + str(len(preview.skipped_files)),
                    "",
                    manager.format_audit(preview.audit),
                    "",
                    label("لم يتم تثبيت أي ملف بعد. راجع النتيجة ثم اضغط زر التثبيت."),
                ]
                risk = str(preview.audit.get("risk_level", "unknown"))
                install_button.setText(label("تثبيت المهارة بعد المراجعة"))
                install_button.setEnabled(risk not in {"critical", "unknown"})
            # Names, descriptions, URLs, hashes, endpoints, scopes and audit payloads stay verbatim.
            preview_text.setPlainText("\n".join(rows))
            preview_button.setEnabled(True)
            browse_skill_zip_button.setEnabled(True)
            browse_skill_folder_button.setEnabled(True)
            browse_skill_manifest_button.setEnabled(True)
            browse_claude_plugin_button.setEnabled(True)
            browse_claude_plugin_folder_button.setEnabled(True)
            claude_plugin_github_button.setEnabled(True)

        def failed(message):
            if pending_preview["closed"]:
                return
            pending_preview["value"] = None
            preview_text.setPlainText(_tr("فشل فحص المصدر:\n" + message))
            install_button.setEnabled(False)
            preview_button.setEnabled(True)
            browse_skill_zip_button.setEnabled(True)
            browse_skill_folder_button.setEnabled(True)
            browse_skill_manifest_button.setEnabled(True)
            browse_claude_plugin_button.setEnabled(True)
            browse_claude_plugin_folder_button.setEnabled(True)
            claude_plugin_github_button.setEnabled(True)

        bridge.ready_callback = ready
        bridge.failed_callback = failed
        worker.preview_ready.connect(bridge.deliver_preview)
        worker.failed.connect(bridge.deliver_failure)
        _ACTIVE_EXTENSION_WORKERS.add(worker)
        worker.finished.connect(lambda worker=worker: _ACTIVE_EXTENSION_WORKERS.discard(worker))
        worker.finished.connect(lambda: workers.remove(worker) if worker in workers else None)
        worker.start()

    def preview_skill():
        url = source_input.text().strip()
        if not url:
            QMessageBox.information(dialog, "مصدر المهارة", "أدخل رابط مستودع GitHub أو رابط مجلد المهارة.")
            return
        start_skill_preview(url, "github")

    def browse_local_skill_zip():
        path, _kind = QFileDialog.getOpenFileName(
            dialog,
            "استيراد مهارة من ZIP",
            "",
            "Skill packages (*.zip *.skill);;ZIP files (*.zip);;All files (*.*)",
        )
        if path:
            start_skill_preview(path, "archive")

    def browse_local_skill_folder():
        path = QFileDialog.getExistingDirectory(dialog, "اختيار مجلد يحتوي SKILL.md")
        if path:
            start_skill_preview(path, "directory")

    def browse_local_skill_manifest():
        path, _kind = QFileDialog.getOpenFileName(
            dialog,
            "اختيار ملف SKILL.md",
            "",
            "Agent Skill manifest (SKILL.md);;Markdown files (*.md)",
        )
        if path:
            start_skill_preview(path, "manifest")

    def browse_claude_plugin_folder():
        path = QFileDialog.getExistingDirectory(dialog, "اختيار مجلد Claude Code Plugin")
        if path:
            start_skill_preview(path, "claude_plugin")

    def browse_claude_plugin():
        path, _kind = QFileDialog.getOpenFileName(
            dialog,
            "استيراد Claude Code Plugin",
            "",
            "Claude Plugin packages (*.zip);;ZIP files (*.zip);;All files (*.*)",
        )
        if path:
            start_skill_preview(path, "claude_plugin")

    def browse_claude_plugin_github():
        source = claude_plugin_github_input.text().strip()
        if not source:
            QMessageBox.information(
                dialog,
                "مصدر Claude Plugin",
                "أدخل رابط مجلد الإضافة المحدد من GitHub، وليس رابط المستودع العام.",
            )
            return
        start_skill_preview(source, "claude_github")

    def install_preview():
        preview = pending_preview["value"]
        if preview is None:
            return
        if hasattr(preview, "skills") and hasattr(preview, "commands_converted"):
            risks = [str(item.audit.get("risk_level", "unknown")) for item in preview.skills]
            if any(level in {"critical", "unknown"} for level in risks):
                QMessageBox.warning(
                    dialog,
                    "تم رفض التثبيت",
                    "تحتوي الحزمة على مكوّنات ذات مؤشرات حرجة أو فحص غير معروف؛ لن يتم تثبيت أي Skill.",
                )
                return
            allow_high = any(
                level == "high" or item.audit.get("truncated")
                for level, item in zip(risks, preview.skills)
            )
            prompt = (
                f"إضافة Claude: {preview.name}\n"
                f"سيتم تثبيت {len(preview.skills)} مهارة إرشادية محوّلة.\n\n"
                "لن يتم تشغيل Commands أو Agents أو Hooks، ولن يتم تشغيل خوادم MCP أو منحها صلاحيات.\n"
                "قد لا تحتفظ التحويلات بسلوك Claude الأصلي."
            )
            answer = QMessageBox.warning(
                dialog,
                "تأكيد استيراد Claude Plugin",
                prompt + ("\n\nتنبيه: يوجد فحص مرتفع الخطورة أو غير مكتمل." if allow_high else ""),
                QMessageBox.Yes | QMessageBox.Cancel,
                QMessageBox.Cancel,
            )
            if answer != QMessageBox.Yes:
                return
            try:
                result = manager.install_claude_plugin_preview(preview, allow_high_risk=allow_high)
                pending_preview["value"] = None
                install_button.setEnabled(False)
                preview_text.setPlainText(
                    f"تم استيراد {result['installed_count']} مهارة من {result['plugin']}.\n"
                    + "\n".join(f"- {name}" for name in result["skills"])
                    + "\n\nلم يتم تشغيل Commands أو Agents أو Hooks أو خوادم MCP."
                )
                refresh_skills()
            except Exception as exc:
                QMessageBox.critical(dialog, "تعذر استيراد Claude Plugin", str(exc)[:1200])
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
            preview_text.setPlainText(_tr(f"تمت إزالة {name} من مساحة المستخدم."))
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
        catalog_status.setText(_tr("جارٍ البحث في مستودعات GitHub العامة..."))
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
            catalog_status.setText(_tr("تعذر البحث: " + message))
        _run_async("search_github_skill_repositories", (query, 12), success, failure)

    def inspect_repository():
        selected = repository_list.currentItem()
        row = selected.data(Qt.UserRole) if selected else None
        if not isinstance(row, dict):
            return
        inspect_repository_button.setEnabled(False)
        available_skills_list.clear()
        catalog_status.setText(_tr("جارٍ قراءة شجرة الملفات والبحث عن SKILL.md..."))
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
            catalog_status.setText(_tr("تعذر استكشاف المستودع: " + message))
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

    def search_mcp_catalog():
        query = mcp_catalog_query.text().strip()
        mcp_repository_list.clear()
        open_mcp_repository_button.setEnabled(False)
        prepare_mcp_repository_button.setEnabled(False)
        search_mcp_catalog_button.setEnabled(False)
        mcp_catalog_status.setText(_tr("جارٍ البحث في مستودعات GitHub عن خوادم MCP..."))
        def success(rows):
            search_mcp_catalog_button.setEnabled(True)
            mcp_repository_list.clear()
            for row in rows:
                item = QListWidgetItem(
                    f"{row['full_name']}  ★ {row['stars']}\n"
                    f"{row['description']}\nالترخيص: {row['license']} · الفرع: {row['default_branch']}"
                )
                item.setData(Qt.UserRole, row)
                mcp_repository_list.addItem(item)
            mcp_catalog_status.setText(
                f"تم العثور على {len(rows)} مستودع مرشح. افتح README وافحص النقل والمصادقة والترخيص قبل الربط."
                if rows else "لم تظهر نتائج مطابقة. جرّب كلمات مثل database أو browser أو slack."
            )
        def failure(message):
            search_mcp_catalog_button.setEnabled(True)
            mcp_catalog_status.setText(_tr("تعذر البحث عن خوادم MCP: " + message))
        _run_async("search_github_mcp_repositories", (query, 20), success, failure)

    def open_selected_mcp_repository():
        selected = mcp_repository_list.currentItem()
        row = selected.data(Qt.UserRole) if selected else None
        if isinstance(row, dict):
            _open_source_url(row.get("url", ""))

    def prepare_selected_mcp_repository():
        selected = mcp_repository_list.currentItem()
        row = selected.data(Qt.UserRole) if selected else None
        if not isinstance(row, dict):
            return
        slug = (
            "mcp_" + str(row.get("full_name", "community")).lower()
            .replace("/", "_").replace("-", "_").replace(".", "_")
        )[:40]
        server_name.setText(slug)
        server_label.setText(str(row.get("full_name", "خادم MCP")))
        server_url.clear()
        key_env.clear()
        key_header.setText("Authorization")
        key_prefix.setText("Bearer ")
        mcp_note.setText(_tr(
            "تم تجهيز اسم الخادم فقط من مستودع GitHub. افتح README والترخيص وابحث عن "
            "عنوان Streamable HTTP الفعلي وطريقة المصادقة وإصدارات MCP المدعومة. "
            "أدخل العنوان النهائي بنفسك؛ لا تستخدم عنوان GitHub كمضيف MCP. "
            "احفظ قيمة السر في متغير بيئة، ثم أضف الخادم بعد مراجعة صلاحيات أدواته."
        ))
        tabs.setCurrentWidget(mcp_page)
        server_url.setFocus()

    def open_mcp_discovery():
        tabs.setCurrentWidget(mcp_catalog_page)
        search_mcp_catalog()

    def open_slack_skills_discovery():
        tabs.setCurrentWidget(catalog_page)
        repository_list.clear()
        available_skills_list.clear()
        row = {
            "full_name": "slackapi/slack-skills-plugin",
            "url": "https://github.com/slackapi/slack-skills-plugin",
            "description": "Slack official developer skills and MCP integration instructions.",
            "stars": 0,
            "default_branch": "main",
            "license": "MIT",
        }
        item = QListWidgetItem("slackapi/slack-skills-plugin  ·  MIT")
        item.setData(Qt.UserRole, row)
        repository_list.addItem(item)
        repository_list.setCurrentItem(item)
        catalog_status.setText(_tr(
            "مصدر Slack الرسمي للمهارات. اضغط استكشاف المهارات داخل المستودع لعرض SKILL.md ثم اختر المهارة للمعاينة."
        ))
        inspect_repository_button.setEnabled(True)
        use_catalog_skill_button.setEnabled(False)
        inspect_repository()

    def _open_source_url(url):
        if url:
            QDesktopServices.openUrl(QUrl(str(url)))

    def open_skill_discovery():
        tabs.setCurrentWidget(catalog_page)
        catalog_query.setText("Anthropic")
        search_catalog()

    def open_skill_install():
        tabs.setCurrentWidget(skills_page)
        source_input.setFocus()

    def open_claude_plugin_import():
        tabs.setCurrentWidget(skills_page)
        claude_plugin_github_input.setFocus()

    def open_mcp_management():
        tabs.setCurrentWidget(mcp_page)

    def open_bundled_skill(skill_name):
        _reset_installed_skill_filters(installed_search, category_filter, favorites_only)
        refresh_skills()
        tabs.setCurrentWidget(skills_page)
        selected = None
        for index in range(skills_list.count()):
            item = skills_list.item(index)
            if item.data(Qt.UserRole) == skill_name:
                selected = item
                break
        if selected is not None:
            skills_list.setCurrentItem(selected)
            preview_text.setPlainText(_tr(
                f"مهارة {skill_name} مدمجة داخل VEIO ومتاحة لـLUNA. "
                "استخدم اسم المهارة أو اطلب من LUNA تنفيذ المهمة المناسبة."
            ))
        else:
            preview_text.setPlainText(_tr(
                f"لم تظهر المهارة {skill_name} في سجل المهارات؛ حدّث القائمة وافحص تشخيصات المهارات."
            ))

    def open_research_focus(label, guidance):
        open_bundled_skill("web-researcher")
        preview_text.setPlainText(
            _tr("مسار ") + _tr(label) + _tr(" جاهز باستخدام مهارة البحث المدمجة.")
            + "\n\n" + str(guidance) + "\n\n"
            + _tr("ستحتاج إلى طلب البحث في المحادثة؛ فتح البطاقة لا يبدأ بحثًا ولا ينفذ حجزًا أو شراءً.")
        )

    def open_routine_skill():
        open_bundled_skill("holix-cron")
        preview_text.setPlainText(_tr(
            "مهارة التذكيرات مدمجة في LUNA. استخدم المحادثة لتحديد التذكيرات والعادات العامة "
            "التي تريد تنظيمها، وسيطلب النظام موافقتك قبل حفظ أي تذكير."
        ))

    def configure_mcp_template(
        name,
        label,
        endpoint,
        token_env,
        setup_notes,
        security_note,
        key_header_value="Authorization",
        key_prefix_value="Bearer ",
        oauth_enabled_value=False,
        oauth_client_id_env_value="",
        oauth_client_secret_env_value="",
        oauth_scope_value="",
        oauth_auth_method_value="none",
    ):
        server_name.setText(name)
        server_label.setText(label)
        server_url.setText(endpoint)
        key_env.setText(token_env)
        key_header.setText(key_header_value)
        key_prefix.setText(key_prefix_value)
        oauth_enabled_checkbox.setChecked(bool(oauth_enabled_value))
        oauth_client_id_env.setText(oauth_client_id_env_value)
        oauth_client_secret_env.setText(oauth_client_secret_env_value)
        oauth_scope.setText(oauth_scope_value)
        oauth_auth_method_index = oauth_auth_method.findData(oauth_auth_method_value)
        if oauth_auth_method_index >= 0:
            oauth_auth_method.setCurrentIndex(oauth_auth_method_index)
        mcp_note.setText(
            _tr("قالب جاهز من متجر VEIO. ")
            + _tr(setup_notes)
            + " "
            + _tr("لا تكتب قيمة أي سر هنا؛ اكتب اسم متغير البيئة فقط. ")
            + _tr(security_note)
        )
        tabs.setCurrentWidget(mcp_page)
        server_url.setFocus()
        QMessageBox.information(
            dialog,
            _tr("تم تجهيز إعداد التكامل"),
            _tr(
                f"تم ملء بيانات {label} فقط. لم يتم حفظها أو الاتصال بالخادم.\n\n"
                f"شغّل الخادم أولًا وفق متطلباته، وضع السر في متغير البيئة المحلي "
                f"{token_env or '(لا يحتاج VEIO إلى ترويسة سر)'}، ثم راجع العنوان واضغط «إضافة الخادم». "
                "اختبار الاتصال واستخدام الأدوات سيظلان خاضعين لموافقات VEIO."
            )
        )

    def open_github_native_setup():
        answer = QMessageBox.question(
            dialog,
            "ربط GitHub في VEIO",
            _tr(
                "VEIO يحتوي بالفعل على عميل GitHub أصلي للقراءة فقط: معلومات المستودعات، "
                "قضايا وPull Requests، استعراض المجلدات وقراءة الملفات النصية.\n\n"
                "للتفعيل، أنشئ Fine-grained Personal Access Token بصلاحيات قراءة فقط "
                "(Metadata وContents وIssues وPull requests)، ثم احفظه باسم GITHUB_TOKEN "
                "في ملف .env قبل تشغيل VEIO. لا تضع المفتاح هنا أو داخل integrations.json.\n\n"
                "هل تفتح صفحة إنشاء Fine-grained token؟"
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            _open_source_url("https://github.com/settings/personal-access-tokens/new")

    def open_google_calendar_setup():
        QMessageBox.information(
            dialog,
            "Google Calendar — قراءة فقط",
            _tr(
                "يوجد في VEIO تكامل Google Calendar أصلي يقرأ أحداث التقويم الأساسي فقط.\n\n"
                "1) أنشئ OAuth Desktop App من Google Cloud Console وفعّل Google Calendar API.\n"
                "2) احفظ ملف credentials JSON خارج مستودع VEIO.\n"
                "3) عيّن LUNA_GOOGLE_OAUTH_CLIENT_FILE إلى مسار الملف في بيئة تشغيل VEIO.\n"
                "4) ثبّت الاعتمادات المحددة فقط: python -m pip install google-api-python-client google-auth-oauthlib google-auth-httplib2.\n\n"
                "لا يضيف هذا التكامل أحداثًا أو يعدلها، وكل قراءة تحتاج موافقة الشبكة المركزية."
            ),
        )
        _open_source_url("https://console.cloud.google.com/apis/credentials")

    def open_python_import():
        if plugin_runtime is None:
            QMessageBox.information(
                dialog,
                "إضافات Python",
                "مشغل إضافات Python غير مهيأ في هذه النسخة.",
            )
            return
        try:
            from loky_plugin_signatures import SigstorePluginVerifier
            if not SigstorePluginVerifier.is_available():
                raise RuntimeError("الاعتماد الاختياري Sigstore غير مثبت.")
        except Exception:
            tabs.setCurrentWidget(plugins_page)
            QMessageBox.information(
                dialog,
                "التحقق من التوقيع غير متاح",
                "لتفعيل استيراد الحزم الموقّعة، ثبّت الاعتماد الاختياري من "
                "requirements-plugin-verification.txt. يمكنك مراجعة الإضافات المحلية "
                "من صفحة إضافات Python، لكن الاستيراد المحلي لا يثبت هوية الناشر.",
            )
            return
        open_signed_plugin_import_dialog(dialog, plugin_runtime, refresh_plugins)

    def refresh_installed_overview():
        skills_count, skills_summary, skills_list_widget, _ = skills_installed_group[1:]
        mcp_count, mcp_summary, mcp_list_widget, _ = mcp_installed_group[1:]
        python_count, python_summary, python_list_widget, _ = python_installed_group[1:]
        native_count, native_summary, native_list_widget, _ = native_integrations_group[1:]

        for widget in (skills_list_widget, mcp_list_widget, python_list_widget, native_list_widget):
            widget.clear()

        try:
            skill_rows = manager.list_installed_skills()
        except Exception as exc:
            skill_rows = []
            skills_summary.setText(_tr("تعذر قراءة المهارات: " + str(exc)[:180]))
        else:
            skills_summary.setText(_tr(f"{len(skill_rows)} مهارة متاحة في سجل LUNA."))
        skills_count.setText(str(len(skill_rows)))
        for row in skill_rows[:80]:
            name = str(row.get("name", "مهارة"))
            state = "مثبتة" if row.get("managed_by_veio") else "مدمجة"
            skills_list_widget.addItem(QListWidgetItem(f"{name}  ·  {state}"))

        try:
            mcp_rows = manager.list_mcp_servers()
        except Exception as exc:
            mcp_rows = []
            mcp_summary.setText(_tr("تعذر قراءة إعدادات MCP: " + str(exc)[:180]))
        else:
            mcp_summary.setText(_tr(f"{len(mcp_rows)} خادم محفوظ؛ لا يعني ذلك أنه متصل حاليًا."))
        mcp_count.setText(str(len(mcp_rows)))
        for row in mcp_rows[:80]:
            label = str(row.get("label") or row.get("name") or "MCP")
            if not row.get("key_env"):
                configured = "لا يحتاج مفتاحًا في VEIO"
            elif row.get("configured"):
                configured = "متغير البيئة مضبوط"
            else:
                configured = "متغير البيئة غير مضبوط"
            mcp_list_widget.addItem(QListWidgetItem(f"{label}  ·  {configured}"))

        try:
            python_rows = plugin_runtime.list_plugins() if plugin_runtime is not None else []
        except Exception as exc:
            python_rows = []
            python_summary.setText(_tr("تعذر قراءة إضافات Python: " + str(exc)[:180]))
        else:
            python_summary.setText(
                "إضافات محلية مثبتة؛ التشغيل يحتاج Eryx وموافقة مستقلة."
                if python_rows else
                "لا توجد إضافات Python مثبتة حاليًا."
            )
        python_count.setText(str(len(python_rows)))
        for row in python_rows[:80]:
            python_list_widget.addItem(
                QListWidgetItem(f"{row.get('name', row.get('id', 'Python'))}  ·  v{row.get('version', '?')}")
            )

        try:
            hub = getattr(manager, "integration_hub", None)
            native_rows = hub.status() if hub is not None else []
            custom_names = {str(row.get("name", "")) for row in mcp_rows}
            visible_native_rows = [
                row for row in native_rows
                if isinstance(row, dict) and (
                    row.get("kind") in {"github", "google_calendar", "local", "capability"}
                    or (row.get("kind") in {"mcp", "a2a"} and str(row.get("name", "")) not in custom_names)
                )
            ]
        except Exception as exc:
            visible_native_rows = []
            native_summary.setText(_tr("تعذر قراءة حالة التكاملات الأصلية: " + str(exc)[:180]))
        else:
            native_summary.setText(
                f"{len(visible_native_rows)} تكامل/محرك أصلي؛ الحالة لا تعني بدء اتصال."
            )
        native_count.setText(str(len(visible_native_rows)))
        state_labels = {
            "ready": "جاهز",
            "missing_key": "المفتاح غير مضبوط",
            "needs_setup": "يحتاج إعداد",
            "unsupported": "غير مدعوم",
            "misconfigured": "إعداد غير مكتمل",
        }
        for row in visible_native_rows[:100]:
            label = str(row.get("label") or row.get("name") or "تكامل VEIO")
            state = state_labels.get(str(row.get("state", "")), str(row.get("state", "غير معروف")))
            list_item = QListWidgetItem(f"{label}  ·  {state}")
            list_item.setToolTip(str(row.get("detail", ""))[:1200])
            native_list_widget.addItem(list_item)

    def show_store_details(item):
        details = QDialog(dialog)
        details.setWindowTitle(_tr("تفاصيل المكوّن — " + item["title"]))
        details.setMinimumWidth(470)
        details.setLayoutDirection(Qt.RightToLeft)
        details_layout = QVBoxLayout(details)
        details_title = QLabel(item["title"])
        details_title.setObjectName("pageTitle")
        details_layout.addWidget(details_title)
        category_label = QLabel(item["category_label"])
        category_label.setObjectName("extensionStoreMeta")
        details_layout.addWidget(category_label)
        description = QLabel(item["description"])
        description.setWordWrap(True)
        details_layout.addWidget(description)
        source_label = QLabel("المصدر: " + item.get("url", "ميزة داخل VEIO"))
        source_label.setWordWrap(True)
        source_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        source_label.setObjectName("workspaceCardHint")
        details_layout.addWidget(source_label)
        license_label = QLabel("الترخيص: " + item.get("license", "غير منطبق"))
        license_label.setWordWrap(True)
        license_label.setObjectName("workspaceCardHint")
        details_layout.addWidget(license_label)
        trust_label = QLabel(item.get("trust_note", "راجع المصدر والصلاحيات قبل الإضافة."))
        trust_label.setWordWrap(True)
        trust_label.setObjectName("extensionTrustNote")
        details_layout.addWidget(trust_label)
        actions = QHBoxLayout()
        primary = QPushButton(item["action_label"])
        primary.setObjectName("extensionPrimaryAction")
        primary.setEnabled(bool(item.get("enabled", True)))
        primary.clicked.connect(lambda: (details.accept(), item["action"]()))
        actions.addWidget(primary)
        if item.get("url"):
            open_source = QPushButton("فتح المصدر")
            open_source.setObjectName("extensionSecondaryAction")
            open_source.clicked.connect(lambda: _open_source_url(item["url"]))
            actions.addWidget(open_source)
        close_details = QPushButton("إغلاق")
        close_details.setObjectName("extensionSecondaryAction")
        close_details.clicked.connect(details.accept)
        actions.addWidget(close_details)
        details_layout.addLayout(actions)
        details.exec()

    def build_store_card(item):
        card = QFrame()
        card.setObjectName("extensionStoreCard")
        card.setMinimumHeight(188)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 13, 14, 13)
        card_layout.setSpacing(9)

        top = QHBoxLayout()
        icon = QLabel(item["icon"])
        icon.setObjectName("extensionStoreIcon")
        icon.setAlignment(Qt.AlignCenter)
        icon.setFixedSize(48, 48)
        top.addWidget(icon)
        title_column = QVBoxLayout()
        name = QLabel(item["title"])
        name.setObjectName("extensionStoreName")
        name.setWordWrap(True)
        category = QLabel(item["category_label"])
        category.setObjectName("extensionStoreMeta")
        title_column.addWidget(name)
        title_column.addWidget(category)
        top.addLayout(title_column, 1)
        top.addStretch(1)
        card_layout.addLayout(top)

        description = QLabel(item["short_description"])
        description.setObjectName("extensionStoreDescription")
        description.setWordWrap(True)
        description.setMinimumHeight(46)
        card_layout.addWidget(description, 1)

        footer = QHBoxLayout()
        action = QPushButton(item["action_label"])
        action.setObjectName("extensionPrimaryAction")
        action.setEnabled(bool(item.get("enabled", True)))
        if not item.get("enabled", True):
            action.setToolTip(item.get("disabled_reason", "هذا الخيار غير متاح حاليًا."))
        action.clicked.connect(item["action"])
        details = QPushButton("التفاصيل")
        details.setObjectName("extensionSecondaryAction")
        details.clicked.connect(lambda _checked=False, item=item: show_store_details(item))
        footer.addWidget(action)
        footer.addStretch(1)
        footer.addWidget(details)
        card_layout.addLayout(footer)
        return card

    def refresh_store_cards():
        query = store_search.text().strip().casefold()
        selected_category = store_category.currentData()
        visible_cards = []
        for card, _item in store_card_rows:
            store_grid.removeWidget(card)
        for card, item in store_card_rows:
            haystack = " ".join((
                item["title"],
                item["description"],
                item["category_label"],
                " ".join(item.get("tags", [])),
                item.get("url", ""),
            )).casefold()
            matches_query = not query or query in haystack
            matches_category = selected_category == "all" or item["category"] == selected_category
            card.setVisible(matches_query and matches_category)
            if matches_query and matches_category:
                visible_cards.append(card)
        for index, card in enumerate(visible_cards):
            store_grid.addWidget(card, index // 2, index % 2)
        store_empty_state.setVisible(not visible_cards)

    def initialize_store():
        sources = {row.get("kind"): row for row in manager.catalog_sources()}
        skill_source = sources.get("skills", {})
        mcp_source = sources.get("mcp", {})
        reference_source = sources.get("reference", {})

        try:
            from loky_plugin_signatures import SigstorePluginVerifier
            signature_available = SigstorePluginVerifier.is_available()
        except Exception:
            signature_available = False

        store_items = [
            {
                "title": "Anthropic Agent Skills",
                "icon": "✦",
                "category": "skills",
                "category_label": "مهارات وتعليمات LUNA",
                "short_description": "مستودع مفتوح لمهارات SKILL.md. استكشف المهارات واختر ما تحتاجه بعد فحص المصدر.",
                "description": skill_source.get("description", "مهارات معيارية بصيغة SKILL.md."),
                "url": skill_source.get("url", "https://github.com/anthropics/skills"),
                "license": skill_source.get("license", "راجع ترخيص كل مهارة قبل إعادة التوزيع."),
                "trust_note": "المهارات تعليمات غير موثوقة وليست ملفات تنفيذ. يراجع VEIO محتواها قبل التثبيت ولا يشغّل scripts.",
                "action_label": "استكشف المهارات",
                "action": open_skill_discovery,
                "tags": ["anthropic", "skills", "agent", "design", "coding", "research"],
                "enabled": True,
            },
            {
                "title": "Claude Code Plugins — الدليل الرسمي",
                "icon": "C",
                "category": "skills",
                "category_label": "مهارات وإضافات Claude",
                "short_description": "تصفّح إضافات Claude Code الرسمية واستورد الحزم المتوافقة كمهارات VEIO بعد معاينتها.",
                "description": (
                    "الدليل الرسمي لإضافات Claude Code من Anthropic. يمكن أن تحتوي الإضافة على Skills وCommands وAgents وHooks وملفات MCP. "
                    "يحوّل VEIO المهارات والأوامر ووصف الوكلاء إلى إرشادات فقط، ويعرض Hooks وMCP للمراجعة دون تشغيل تلقائي. "
                    "هذا ليس تشغيلًا أصليًا لكل وظائف Claude Plugin."
                ),
                "url": "https://github.com/anthropics/claude-plugins-official",
                "license": "تراخيص الحزم تختلف؛ راجع LICENSE لكل إضافة قبل إعادة التوزيع.",
                "trust_note": (
                    "نزّل ZIP لإضافة واحدة أو اختر مجلدها محليًا. راجع معاينة الملفات ونتيجة الأمان قبل التثبيت. "
                    "لا يتم تشغيل Hooks أو scripts أو أوامر MCP، ولا تنتقل صلاحيات Claude إلى VEIO."
                ),
                "action_label": "استيراد Claude Plugin",
                "action": open_claude_plugin_import,
                "tags": ["claude", "anthropic", "plugins", "skills", "agents", "commands", "hooks", "mcp", "official"],
                "enabled": True,
            },
            {
                "title": "MCP Servers Directory",
                "icon": "⌘",
                "category": "mcp",
                "category_label": "أدوات وتوصيلات",
                "short_description": "فهرس لاكتشاف خوادم MCP. تصفح المصدر، ثم أضف الخادم يدويًا بعد مراجعة ناشره وصلاحياته.",
                "description": mcp_source.get("description", "فهرس لاكتشاف خوادم MCP؛ تراخيص الخوادم تختلف."),
                "url": mcp_source.get("url", "https://github.com/mcpHQ/awesome-mcp-servers"),
                "license": mcp_source.get("license", "تراخيص الخوادم المدرجة تختلف ويجب مراجعتها لكل مشروع."),
                "trust_note": "إضافة عنوان الخادم لا تبدأ الاتصال. اختبار الاتصال أو استخدام الأدوات يخضع لموافقات VEIO المركزية.",
                "action_label": "إدارة خوادم MCP",
                "action": open_mcp_management,
                "tags": ["mcp", "tools", "servers", "integrations"],
                "enabled": True,
            },
            {
                "title": "OpenVoiceOS Skill Lifecycle",
                "icon": "◈",
                "category": "reference",
                "category_label": "مرجع معماري",
                "short_description": "مرجع مفتوح لدورة حياة المهارات وإدارتها. يُستخدم للاستلهام والمقارنة، وليس للتثبيت داخل VEIO.",
                "description": reference_source.get("description", "مرجع لدورة حياة المهارات والتحديث."),
                "url": reference_source.get("url", "https://github.com/OpenVoiceOS/ovos-core"),
                "license": reference_source.get("license", "راجع ترخيص المصدر الأصلي."),
                "trust_note": "هذا مرجع برمجي فقط. المتجر لا يثبت runtime الخاص بـOpenVoiceOS ولا ينسخ صلاحياته.",
                "action_label": "فتح المرجع",
                "action": lambda: _open_source_url(reference_source.get("url", "https://github.com/OpenVoiceOS/ovos-core")),
                "tags": ["openvoiceos", "skills", "lifecycle", "reference"],
                "enabled": True,
            },
            {
                "title": "إضافة مهارة من رابط GitHub",
                "icon": "＋",
                "category": "skills",
                "category_label": "إضافة مهارة",
                "short_description": "أدخل رابط مجلد مهارة محدد، ثم اعرض الملفات ونتيجة الفحص قبل التثبيت.",
                "description": "مسار التثبيت الحالي يقبل رابط GitHub مباشرًا، ويفحص بنية المهارة ومحتوياتها قبل أي تثبيت.",
                "url": "https://github.com/anthropics/skills",
                "license": "يعتمد على ترخيص كل مستودع ومهارة.",
                "trust_note": "لن يتم تثبيت شيء بمجرد فتح الصفحة. يجب تنفيذ المعاينة ومراجعة نتيجة الفحص ثم تأكيد التثبيت.",
                "action_label": "إضافة برابط",
                "action": open_skill_install,
                "tags": ["skills", "github", "install", "link"],
                "enabled": True,
            },
            {
                "title": "إضافات Python الموقّعة",
                "icon": "⌘",
                "category": "python",
                "category_label": "Python داخل WebAssembly",
                "short_description": "استيراد حزمة ZIP موثقة بهوية GitHub Actions وتوقيع Sigstore قبل المعاينة والتثبيت.",
                "description": "يقبل VEIO ملفي veio-plugin.json وplugin.py فقط بعد التحقق من توقيع الحزمة وهوية المستودع وملف Workflow ووسم الإصدار.",
                "url": "https://github.com/sigstore/sigstore-python",
                "license": "Apache-2.0 (Sigstore Python).",
                "trust_note": "التوقيع يثبت المصدر وسلامة الملف، ولا يثبت خلو الكود من السلوك الضار. فحص الكود وموافقة المستخدم مطلوبان، والتشغيل يحتاج Eryx.",
                "action_label": "استيراد حزمة موقّعة",
                "action": open_python_import,
                "tags": ["python", "sigstore", "wasm", "eryx", "signed"],
                "enabled": signature_available and plugin_runtime is not None,
                "disabled_reason": "ثبّت requirements-plugin-verification.txt وتأكد من تهيئة مشغل Python لتفعيل هذا المسار.",
            },
            {
                "title": "تذكيرات ومواعيد LUNA",
                "icon": "◷",
                "category": "daily",
                "category_label": "تنظيم اليوم",
                "short_description": "إنشاء تذكيرات لمرة واحدة أو متكررة ومراجعة المواعيد وإلغاء التذكير المحدد.",
                "description": "ميزة holix-cron المدمجة تستخدم مدير تذكيرات LUNA الدائم وموافقات الكتابة المركزية. لا تنشئ مهامًا عشوائية في الخلفية ولا تشغّل كودًا مجدولًا.",
                "license": "ميزة مدمجة في VEIO",
                "trust_note": "إنشاء أو إلغاء التذكير يحتاج موافقتك الحية. لن نقول إن التذكير حُفظ إلا بعد رجوع معرّف فعلي من أداة LUNA.",
                "action_label": "فتح مهارة التذكيرات",
                "action": lambda _checked=False: open_bundled_skill("holix-cron"),
                "tags": ["reminder", "calendar", "routine", "daily", "schedule"],
                "enabled": True,
            },
            {
                "title": "العادات والروتين اليومي",
                "icon": "◉",
                "category": "wellness",
                "category_label": "عادات وصحة عامة",
                "short_description": "تنظيم تذكيرات للاستراحة والحركة والنوم وشرب الماء والعادات التي تريد الاستمرار عليها.",
                "description": "يعيد استخدام مدير التذكيرات المحلي في LUNA عبر holix-cron. لا يحتاج متعقبًا صحيًا أو حسابًا خارجيًا، ولا يقدم تشخيصًا أو توصيات طبية.",
                "license": "ميزة تذكيرات مدمجة في VEIO",
                "trust_note": "يمكنك استخدامه لعادات عامة فقط. لا تضع بيانات صحية حساسة في التذكير، وأي إنشاء أو إلغاء يحتاج موافقتك.",
                "action_label": "نظّم روتينك",
                "action": lambda _checked=False: open_routine_skill(),
                "tags": ["habits", "routine", "wellbeing", "sleep", "hydration", "breaks"],
                "enabled": True,
            },
            {
                "title": "مدرب الصحة والحياة — AI Health Coach",
                "icon": "♥",
                "category": "wellness",
                "category_label": "الصحة والرفاه",
                "short_description": "تنظيم المعلومات والسجلات التي تختار مشاركتها عن الصحة والعادات والنشاط والتغذية والنوم، مع مراجعات مبنية على الأدلة.",
                "description": "مهارة VEIO مكيّفة من ai-health-coach المفتوح بترخيص MIT. تم حذف سكربتات المصدر، وتستخدم أدوات VEIO المصرح بها فقط. لا تحفظ معلومات صحية حساسة من دون موافقتك، ولا تشخّص أو تصف علاجًا.",
                "url": "https://github.com/robbertvanempel/ai-health-coach",
                "license": "MIT — التعديلات موثقة داخل SKILL.md وملف LICENSE.",
                "trust_note": "يطلب إذنًا صريحًا قبل إنشاء سجل صحي أو حفظ أي بيانات. لا يشغل سكربتات، ولا يعدّل أدوية، ولا يستبدل الطبيب أو المختص.",
                "action_label": "افتح مدرب الصحة",
                "action": lambda _checked=False: open_bundled_skill("ai-health-coach"),
                "tags": ["health", "wellness", "fitness", "nutrition", "sleep", "wearables", "journal", "evidence"],
                "enabled": True,
            },
            {
                "title": "الصحة الطبية وفهم التحاليل",
                "icon": "✚",
                "category": "wellness",
                "category_label": "الصحة الطبية",
                "short_description": "شرح المعلومات الطبية العامة وتنظيم الأعراض والملفات وتجهيز أسئلة الموعد الطبي.",
                "description": "مهارة تعليمية ومساندة للتواصل مع المختصين. لا تشخّص، ولا تفسر تحليلًا كتشخيص، ولا تستبدل الرعاية الطبية.",
                "license": "VEIO-native",
                "trust_note": "في الطوارئ توجّه للرعاية العاجلة. المعلومات الطبية المتغيرة أو عالية المخاطر تحتاج مصادر رسمية حديثة.",
                "action_label": "افتح المهارة",
                "action": lambda _checked=False: open_bundled_skill("medical-health"),
                "tags": ["medical", "health", "symptoms", "lab", "doctor", "care-navigation"],
                "enabled": True,
            },
            {
                "title": "ذكاء الأدوية والتداخلات",
                "icon": "⚕",
                "category": "wellness",
                "category_label": "الأدوية",
                "short_description": "ترتيب قائمة الأدوية والمكملات ومراجعة معلومات الآثار الجانبية وأسئلة الصيدلي.",
                "description": "تنظيم ومعلومات تثقيفية فقط. لا يبدأ دواءً ولا يوقفه ولا يغير جرعته، وفحص التداخلات ليس ضمانًا للسلامة.",
                "license": "VEIO-native",
                "trust_note": "يتطلب التحقق من مصادر دوائية رسمية حديثة، ومراجعة صيدلي أو طبيب لأي قرار أو تعارض محتمل.",
                "action_label": "افتح المهارة",
                "action": lambda _checked=False: open_bundled_skill("medication-intelligence"),
                "tags": ["medication", "medicine", "drug", "interactions", "side-effects", "pharmacy"],
                "enabled": True,
            },
            {
                "title": "ذكاء التغذية والوجبات",
                "icon": "◒",
                "category": "wellness",
                "category_label": "التغذية",
                "short_description": "أفكار وجبات وخطط تسوق وعادات أكل عملية حسب الوقت والميزانية والتفضيلات.",
                "description": "تغذية عامة غير علاجية، تركز على الاستدامة والتنوع الغذائي، ولا تقدم حميات قاسية أو علاجًا غذائيًا لحالة مرضية.",
                "license": "VEIO-native",
                "trust_note": "الحميات العلاجية واضطرابات الأكل والحالات المعقدة تحتاج مختص تغذية أو طبيبًا.",
                "action_label": "افتح المهارة",
                "action": lambda _checked=False: open_bundled_skill("nutrition-intelligence"),
                "tags": ["nutrition", "food", "meal-plan", "hydration", "grocery", "diet"],
                "enabled": True,
            },
            {
                "title": "ذكاء اللياقة والتمارين",
                "icon": "↗",
                "category": "wellness",
                "category_label": "اللياقة",
                "short_description": "خطط نشاط وتمارين تدريجية تتناسب مع وقتك والمعدات المتاحة ومستوى الاستشفاء.",
                "description": "مهارة لياقة عامة وتسجيل النشاط، وليست تشخيصًا للإصابات أو تصريحًا طبيًا للعودة للرياضة.",
                "license": "VEIO-native",
                "trust_note": "توقف عند أعراض مقلقة أو إصابة حادة واطلب تقييمًا مناسبًا؛ لا تشجع على التدريب مع الألم الخطير.",
                "action_label": "افتح المهارة",
                "action": lambda _checked=False: open_bundled_skill("fitness-intelligence"),
                "tags": ["fitness", "exercise", "workout", "training", "recovery", "mobility"],
                "enabled": True,
            },
            {
                "title": "ذكاء النوم والاستشفاء",
                "icon": "☾",
                "category": "wellness",
                "category_label": "النوم",
                "short_description": "مذكرات نوم ومراجعة العادات والمواعيد والاتجاهات على مدى عدة أيام.",
                "description": "تحسين عادات النوم وفهم السجلات فقط، وليس تشخيص الأرق أو انقطاع النفس أو علاج اضطرابات النوم.",
                "license": "VEIO-native",
                "trust_note": "بيانات مراحل النوم من الساعات تقديرية. الأعراض المستمرة أو النعاس الخطير تحتاج تقييمًا طبيًا.",
                "action_label": "افتح المهارة",
                "action": lambda _checked=False: open_bundled_skill("sleep-intelligence"),
                "tags": ["sleep", "recovery", "routine", "wearables", "rest"],
                "enabled": True,
            },
            {
                "title": "الرفاه النفسي والعادات الداعمة",
                "icon": "♡",
                "category": "wellness",
                "category_label": "الرفاه النفسي",
                "short_description": "تأملات داعمة وإدارة ضغط وتمارين تهدئة وخطوات صغيرة للعناية بالنفس.",
                "description": "دعم يومي غير علاجي. لا يشخّص الاضطرابات النفسية ولا يدّعي تقديم علاج نفسي أو خدمة طوارئ.",
                "license": "VEIO-native",
                "trust_note": "عند وجود خطر مباشر على السلامة، يوجّه إلى خدمات الطوارئ أو الدعم العاجل. لا يحفظ اليوميات النفسية تلقائيًا.",
                "action_label": "افتح المهارة",
                "action": lambda _checked=False: open_bundled_skill("mental-wellness"),
                "tags": ["mental-wellness", "stress", "mood", "journaling", "habits", "mindfulness"],
                "enabled": True,
            },
            {
                "title": "Android Health Connect — HealthQuery",
                "icon": "⌁",
                "category": "wellness",
                "category_label": "ربط بيانات الصحة",
                "short_description": "مشروع مفتوح لمزامنة بيانات Health Connect إلى قاعدة SQLite خاصة وإتاحتها للقراءة عبر MCP.",
                "description": "HealthQuery مشروع MIT مستقل، يجمع تطبيق Android مرافقًا وخادمًا ذاتيًا مع أدوات MCP للقراءة. يتطلب Docker وHTTPS وإعدادًا يدويًا؛ لم يتم تثبيته أو ربطه بحسابك.",
                "url": "https://github.com/PaysanCorrezien/healthquery",
                "license": "MIT",
                "trust_note": "لا تفتح الخادم على الإنترنت مباشرة. استخدم HTTPS وجدار حماية وأسرارًا منفصلة، وراجع النسخ الاحتياطي وصلاحيات Health Connect قبل ربط أي بيانات.",
                "action_label": "عرض المشروع ومتطلبات الإعداد",
                "action": lambda _checked=False: _open_source_url("https://github.com/PaysanCorrezien/healthquery"),
                "tags": ["health-connect", "android", "wearables", "sleep", "heart-rate", "steps", "mcp", "self-hosted"],
                "enabled": True,
            },
            {
                "title": "منظّم الحياة اليومية — Life Admin",
                "icon": "▦",
                "category": "daily",
                "category_label": "شؤون الحياة والمواعيد",
                "short_description": "ترتيب الفواتير والمواعيد والتجديدات والأوراق والمتابعات في خطة واقعية.",
                "description": "مهارة VEIO لتنظيم المسؤوليات اليومية، وإعداد قوائم المستندات والمسودات والمواعيد. لا تدفع أو ترسل أو تلغي أو تحجز تلقائيًا.",
                "url": "https://github.com/wreggyy/life-admin-os-skill",
                "license": "VEIO-native — محتوى أصلي؛ المصدر الخارجي مرجع بحثي فقط ولم تُنسخ ملفاته.",
                "trust_note": "لا تحفظ بياناتك أو تنفذ معاملة دون موافقتك. المتطلبات الحكومية والمحلية يجب التحقق منها من المصدر الرسمي.",
                "action_label": "افتح منظّم الحياة",
                "action": lambda _checked=False: open_bundled_skill("life-admin"),
                "tags": ["life-admin", "bills", "appointments", "renewals", "documents", "deadlines", "follow-up"],
                "enabled": True,
            },
            {
                "title": "الميزانية والمال الشخصي",
                "icon": "◈",
                "category": "finance",
                "category_label": "الميزانية والادخار",
                "short_description": "ميزانية شهرية ومراجعة المصروفات وأهداف ادخار ومقارنة خطط سداد الديون.",
                "description": "مهارة VEIO مكيّفة من Open Accountant بترخيص MIT. تزيل أدوات Wilson ولا تتصل بالبنك أو تنفذ تحويلات؛ تعمل من بياناتك التي تشاركها أو من موصل مصرح به.",
                "url": "https://github.com/openaccountant/skills",
                "license": "MIT — مع الاحتفاظ بإشعار الترخيص ونسب المصدر.",
                "trust_note": "دعم تنظيمي وتعليمي فقط؛ لا توصيات استثمارية أو ضريبية، ولا حفظ للبيانات المالية دون موافقة.",
                "action_label": "افتح مهارة الميزانية",
                "action": lambda _checked=False: open_bundled_skill("personal-finance"),
                "tags": ["finance", "budget", "spending", "savings", "debt", "cashflow", "goals"],
                "enabled": True,
            },
            {
                "title": "مراجعة الاشتراكات والتجديدات",
                "icon": "↻",
                "category": "finance",
                "category_label": "الاشتراكات والمصروفات",
                "short_description": "اكتشاف الرسوم المتكررة وتقدير تكلفتها السنوية والتنبيه لزيادات الأسعار والتجديدات.",
                "description": "مهارة مبنية على Open Accountant MIT. تراجع كشفًا تشاركه أو مصدرًا موصولًا للقراءة فقط، ولا تلغي اشتراكًا ولا تعرض بيانات البطاقة كاملة.",
                "url": "https://github.com/openaccountant/skills/tree/main/personal/subscription-audit",
                "license": "MIT — التعديلات موثقة في مجلد المهارة.",
                "trust_note": "كل اشتراك متكرر يظهر كاحتمال يحتاج مراجعتك؛ لا تفترض أن الخدمة غير مستخدمة أو غير مرغوبة.",
                "action_label": "افتح مراجعة الاشتراكات",
                "action": lambda _checked=False: open_bundled_skill("subscription-audit"),
                "tags": ["subscription", "renewal", "recurring", "expense", "billing", "finance"],
                "enabled": True,
            },
            {
                "title": "فرز البريد الذكي",
                "icon": "✉",
                "category": "communication",
                "category_label": "البريد الوارد",
                "short_description": "تجميع الرسائل العاجلة والمهام والمعلومات والتنبيهات المشبوهة في ملخص واضح.",
                "description": "مهارة مكيّفة من Community Agent Skills بترخيص MIT. تستخدم صندوق بريد متصلًا ومصرحًا به إن وُجد؛ وإلا تعمل على الرسائل التي تشاركها فقط.",
                "url": "https://github.com/Cutseven/community-agent-skills",
                "license": "MIT — لا توجد سكربتات أو أدوات خارجية مرفقة.",
                "trust_note": "قراءة وفرز فقط. لا إرسال أو تحويل أو حذف أو أرشفة أو تغيير حالة الرسائل دون معاينة وموافقة صريحة.",
                "action_label": "افتح فرز البريد",
                "action": lambda _checked=False: open_bundled_skill("smart-inbox-triage"),
                "tags": ["email", "inbox", "triage", "urgent", "phishing", "digest", "communication"],
                "enabled": True,
            },
            {
                "title": "مخطّط السفر والرحلات",
                "icon": "✈",
                "category": "travel",
                "category_label": "السفر والرحلات",
                "short_description": "خطط رحلات واقعية مع التحقق من التأشيرات والمواصلات والفنادق والمواعيد والميزانية.",
                "description": "تكييف VEIO من Trip Planner Skill المفتوح بترخيص MIT. يحتفظ بمنهج التحقق ومصادر المعلومات، ولا يضمّن سكربتات الطيران أو قوالب HTML أو الصور. لا يحجز أو يدفع أو يرسل بيانات شخصية.",
                "url": "https://github.com/skywain/trip-planner-skill",
                "license": "MIT — مع الاحتفاظ بإشعار الترخيص ونسب المصدر.",
                "trust_note": "أسعار وساعات وقواعد الدخول تحتاج مصدرًا حديثًا وتاريخ تحقق. الروابط تسهّل الحجز بنفسك؛ لا تتم معاملة السفر تلقائيًا.",
                "action_label": "افتح مخطط السفر",
                "action": lambda _checked=False: open_bundled_skill("travel-planner"),
                "tags": ["travel", "trip", "itinerary", "flight", "hotel", "visa", "route", "budget"],
                "enabled": True,
            },
            {
                "title": "مخطط الوجبات وقائمة المشتريات",
                "icon": "▤",
                "category": "wellness",
                "category_label": "التغذية وتخطيط الوجبات",
                "short_description": "جدول وجبات أسبوعي من مكونات البيت مع قائمة مشتريات مجمعة وتقليل الهدر.",
                "description": "مكيّف من Community Agent Skills بترخيص MIT. يحترم الحساسية والقيود الغذائية، ولا يحتاج أدوات أو متجرًا خارجيًا ولا يطلب الطعام نيابةً عنك.",
                "url": "https://github.com/Cutseven/community-agent-skills/tree/main/skills/meal-planner-grocery",
                "license": "MIT — مع الاحتفاظ بإشعار الترخيص ونسب المصدر.",
                "trust_note": "أي حساسية تُعامل كمنع صارم. لا تُحفظ بيانات الطعام أو الحساسية دون إذن، ولا تتم مشتريات تلقائية.",
                "action_label": "افتح مخطط الوجبات",
                "action": lambda _checked=False: open_bundled_skill("meal-planner-grocery"),
                "tags": ["meal-plan", "grocery", "recipes", "food", "allergy", "waste", "nutrition"],
                "enabled": True,
            },
            {
                "title": "بحث المشتريات ومقارنة المنتجات",
                "icon": "⌕",
                "category": "shopping",
                "category_label": "المشتريات ومقارنة المنتجات",
                "short_description": "قارن المواصفات والسعر والضمان والبائع وخدمة ما بعد البيع قبل الشراء.",
                "description": "مهارة VEIO أصلية لمقارنة المنتجات من مصادر حالية، وفهم التكلفة الكلية والمخاطر وعروض البائعين. لا تشتري أو تدفع أو تحفظ سجل مشتريات دون موافقة.",
                "license": "VEIO-native",
                "trust_note": "الأسعار والمخزون يتغيران؛ تعرض المهارة المصدر وتاريخ التحقق وتفصل ادعاءات البائع عن المواصفات الرسمية.",
                "action_label": "افتح بحث المشتريات",
                "action": lambda _checked=False: open_bundled_skill("shopping-research"),
                "tags": ["shopping", "products", "comparison", "price", "warranty", "seller", "reviews"],
                "enabled": True,
            },
            {
                "title": "التواصل والرسائل",
                "icon": "✉",
                "category": "communication",
                "category_label": "كتابة وتواصل",
                "short_description": "صياغة رسائل البريد، تحديثات العمل، النشرات، الأسئلة الشائعة، ورسائل المتابعة.",
                "description": "مهارة internal-comms المدمجة من مصدر Anthropic Apache-2.0، ومكيّفة للونا وVEIO واللغة العربية والإنجليزية.",
                "url": "https://github.com/anthropics/skills/tree/main/skills/internal-comms",
                "license": "Apache-2.0",
                "trust_note": "تجهز المسودات فقط. الإرسال أو النشر لا يحدث إلا عبر أداة متصلة وبموافقتك الصريحة على النص والجهات.",
                "action_label": "استخدم مهارة التواصل",
                "action": lambda _checked=False: open_bundled_skill("internal-comms"),
                "tags": ["email", "message", "writing", "newsletter", "faq", "communication"],
                "enabled": True,
            },
            {
                "title": "مدرس المذاكرة الذكي",
                "icon": "▤",
                "category": "learning",
                "category_label": "تعلم ومذاكرة",
                "short_description": "تحويل ملفات الدراسة إلى شرح منظم واختبارات وبطاقات مراجعة وخطة لمواضع الضعف.",
                "description": "نسخة VEIO المكيّفة من Study Guide Tutor؛ تقرأ المادة قبل الشرح، وتحافظ على مصطلحات المصدر وأرقامه، وتفصل بين محتوى المادة وأي معلومات خارجية.",
                "url": "https://github.com/bassem-elsodany/study-guide-tutor-skill",
                "license": "Apache-2.0؛ LICENSE وNOTICE محفوظان",
                "trust_note": "تم نقل المنهج والمراجع النصية فقط. لم ننقل أو نشغّل سكريبتات المصدر أو مشغل الدراسة التفاعلي.",
                "action_label": "استخدم مدرس المذاكرة",
                "action": lambda _checked=False: open_bundled_skill("study-guide-tutor"),
                "tags": ["study", "learning", "quiz", "flashcards", "exam", "revision"],
                "enabled": True,
            },
            {
                "title": "بحث ومقارنة يومية",
                "icon": "⌕",
                "category": "daily",
                "category_label": "بحث وقرارات",
                "short_description": "البحث في الويب، مقارنة المعلومات، والتحقق من المصادر قبل اتخاذ قرار.",
                "description": "يعرض مهارتي web-researcher وevidence-first-research الموجودتين بالفعل داخل VEIO، بدون إضافة اعتماد جديد.",
                "license": "مهارات مدمجة في VEIO",
                "trust_note": "مراجعة المصادر لا تعني ضمان صحة كل موقع؛ تظل الروابط والادعاءات قابلة للفحص.",
                "action_label": "افتح مهارات البحث",
                "action": lambda _checked=False: open_bundled_skill("web-researcher"),
                "tags": ["research", "web", "shopping", "travel", "comparison", "fact-check"],
                "enabled": True,
            },
            {
                "title": "تخطيط السفر والرحلات",
                "icon": "✈",
                "category": "travel",
                "category_label": "سفر وتخطيط",
                "short_description": "مقارنة الوجهات وأوقات الزيارة وخطط التنقل والإقامة وتجهيز برنامج رحلة يناسب وقتك.",
                "description": "يعيد استخدام web-researcher الموجود في VEIO للبحث عن وجهات ومصادر حديثة وبناء برنامج قابل للتعديل. الحجوزات والدفع لا تتم من البطاقة.",
                "license": "مهارة بحث مدمجة في VEIO",
                "trust_note": "يجب التحقق من الأسعار والتوافر من مزود الخدمة وقت الحجز. لا تحفظ البطاقة بيانات جواز أو دفع ولا تنفذ حجزًا تلقائيًا.",
                "action_label": "خطط رحلة",
                "action": lambda _checked=False: open_research_focus(
                    "السفر",
                    "اطلب من LUNA مقارنة الوجهات والطقس والمواصلات وأماكن الزيارة، ثم بناء برنامج يومي مع الروابط والتكاليف المؤكدة فقط."
                ),
                "tags": ["travel", "trip", "flight", "hotel", "itinerary", "transport"],
                "enabled": True,
            },
            {
                "title": "مساعد التسوق والمقارنة",
                "icon": "◇",
                "category": "shopping",
                "category_label": "تسوق وقرارات شراء",
                "short_description": "مقارنة المنتجات والمواصفات والأسعار والمراجعات والعثور على بدائل قبل الشراء.",
                "description": "يعيد استخدام مهارة web-researcher والبحث عن المنتجات المتاح في VEIO؛ لا يضيف متجرًا أو بوابة دفع جديدة.",
                "license": "مهارة بحث مدمجة في VEIO",
                "trust_note": "الأسعار والمخزون تتغير؛ راجع المتجر الأصلي وشروط الضمان والشحن. لا تتم أي عملية شراء أو مشاركة بيانات دفع تلقائيًا.",
                "action_label": "قارن المنتجات",
                "action": lambda _checked=False: open_research_focus(
                    "التسوق",
                    "اطلب من LUNA مقارنة الخيارات حسب الميزانية والمواصفات والضمان والشحن، مع روابط مصادر وأسعار مؤرخة إن توفرت."
                ),
                "tags": ["shopping", "products", "price", "comparison", "reviews", "budget"],
                "enabled": True,
            },
            {
                "title": "الملفات والمستندات",
                "icon": "▧",
                "category": "daily",
                "category_label": "ملفات وإنتاجية",
                "short_description": "قراءة وإنشاء ومعالجة ملفات PDF وWord وExcel وPowerPoint والملفات النصية.",
                "description": "اختصارات للمهارات المدمجة docx وpdf وxlsx وpptx وmarkitdown. لا يتم استيراد إطار مستندات جديد.",
                "license": "مهارات مدمجة في VEIO",
                "trust_note": "تظل قراءة الملفات مقيدة بما يستطيع إصدار VEIO الحالي فتحه. لا يتم تشغيل سكريبتات داخل حزم المهارات.",
                "action_label": "افتح مهارات الملفات",
                "action": lambda _checked=False: open_bundled_skill("docx"),
                "tags": ["files", "pdf", "word", "excel", "powerpoint", "documents"],
                "enabled": True,
            },
            {
                "title": "Google Workspace",
                "icon": "G",
                "category": "google_workspace",
                "category_label": "Gmail · Drive · Calendar · Tasks",
                "short_description": "بريد Gmail وملفات Drive والتقويم والمهام وجهات الاتصال من خادم MCP واحد.",
                "description": "مشروع snickery/google-accounts-mcp (MIT) يوفّر 51 أداة عبر Streamable HTTP وBearer auth. يتطلب OAuth Client وPython 3.12+ وتشغيل خدمة خارج VEIO.",
                "url": "https://github.com/snickery/google-accounts-mcp",
                "license": "MIT",
                "trust_note": "الخادم الرسمي للمشروع غير تابع أو معتمد من Google، ويستمع على 0.0.0.0 افتراضيًا. عند تشغيله داخل Docker اربط المنفذ بالـloopback فقط (127.0.0.1:8321:8321) أو احجب الاتصالات الواردة بجدار الحماية. لا تشارك OAuth secrets أو Bearer token.",
                "action_label": "تجهيز اتصال Google",
                "action": lambda _checked=False: configure_mcp_template(
                    "google_workspace",
                    "Google Workspace",
                    "http://127.0.0.1:8321/mcp",
                    "VEIO_GOOGLE_WORKSPACE_TOKEN",
                    "جهّز OAuth Client في Google، وشغّل google-accounts-mcp على المنفذ 8321 مع MCP_BEARER_TOKEN. الخدمة تحتاج Python 3.12+ منفصلًا عن VEIO.",
                    "اربط منفذ Docker على 127.0.0.1 فقط؛ المستودع يذكر أن عنوان الاستماع الداخلي 0.0.0.0 افتراضيًا.",
                ),
                "tags": ["gmail", "google", "drive", "calendar", "tasks", "contacts", "workspace"],
                "enabled": True,
            },
            {
                "title": "Obsidian — ملاحظاتك ومعرفتك",
                "icon": "◈",
                "category": "notes",
                "category_label": "ملاحظات وذاكرة",
                "short_description": "البحث داخل Vault وقراءة الملاحظات وتحريرها وإدارة الوسوم والخصائص.",
                "description": "cyanheads/obsidian-mcp-server (Apache-2.0) يدعم Streamable HTTP على المنفذ 3010 والمسار /mcp، ويتصل بإضافة Obsidian Local REST API.",
                "url": "https://github.com/cyanheads/obsidian-mcp-server",
                "license": "Apache-2.0",
                "trust_note": "ابدأ بمتغير OBSIDIAN_READ_ONLY=true، وحدد OBSIDIAN_READ_PATHS وOBSIDIAN_DENY_PATHS قبل السماح بالكتابة. مفتاح OBSIDIAN_API_KEY يبقى في بيئة الخادم لا في VEIO. احجب المنفذ عن الشبكات غير الموثوقة.",
                "action_label": "تجهيز اتصال Obsidian",
                "action": lambda _checked=False: configure_mcp_template(
                    "obsidian",
                    "Obsidian",
                    "http://127.0.0.1:3010/mcp",
                    "",
                    "ثبّت إضافة Local REST API داخل Obsidian، ثم شغّل obsidian-mcp-server مع MCP_TRANSPORT_TYPE=http وMCP_HTTP_PORT=3010 وOBSIDIAN_API_KEY.",
                    "اجعل OBSIDIAN_READ_ONLY=true كبداية، وحدد مسارات القراءة المسموحة. لا تفعّل أوامر Obsidian الغامضة في البداية.",
                ),
                "tags": ["notes", "obsidian", "knowledge", "vault", "search"],
                "enabled": True,
            },
            {
                "title": "Actual Budget — الميزانية والمصروفات",
                "icon": "＄",
                "category": "finance",
                "category_label": "ميزانية شخصية",
                "short_description": "مراجعة الميزانية والحركات والتصنيفات والاتجاهات ومتابعة المصروفات.",
                "description": "agigante80/actual-mcp-server (MIT) يدعم Streamable HTTP مع Bearer token. عنوانه الافتراضي /http على المنفذ 3600، ويمكنه إخفاء عمليات الكتابة بوضع القراءة فقط.",
                "url": "https://github.com/agigante80/actual-mcp-server",
                "license": "MIT",
                "trust_note": "شغّل الخادم على 127.0.0.1 فقط باستخدام MCP_BRIDGE_BIND_HOST=127.0.0.1 وابدأ بـMCP_READ_ONLY=true. لا تضع كلمة مرور الميزانية أو Sync ID أو Token في عنوان URL أو ملف VEIO.",
                "action_label": "تجهيز اتصال الميزانية",
                "action": lambda _checked=False: configure_mcp_template(
                    "actual_budget",
                    "Actual Budget",
                    "http://127.0.0.1:3600/http",
                    "VEIO_ACTUAL_BUDGET_TOKEN",
                    "شغّل actual-mcp-server بنمط HTTP على المنفذ 3600، واضبط MCP_HTTP_PATH=/http وMCP_SSE_AUTHORIZATION في بيئة الخادم. يلزم أيضًا إعداد ACTUAL_SERVER_URL وبيانات الوصول إلى ميزانيتك.",
                    "اضبط MCP_BRIDGE_BIND_HOST=127.0.0.1 وMCP_READ_ONLY=true أولًا؛ لا تسمح بتعديل أو حذف الحركات قبل مراجعة الصلاحيات.",
                ),
                "tags": ["budget", "finance", "expenses", "transactions", "actual"],
                "enabled": True,
            },
            {
                "title": "Home Assistant — المنزل الذكي",
                "icon": "⌂",
                "category": "home",
                "category_label": "تحكم منزلي متقدم",
                "short_description": "حالة الأجهزة والإضاءة والمناخ والمشاهد والمفاتيح والأتمتة المنزلية.",
                "description": "driin0/ha-mcp-server يدعم Streamable HTTP على المنفذ 47821 والمسار /. المصدر AGPL-3.0 ويعرض واجهة واسعة للتحكم في Home Assistant.",
                "url": "https://github.com/driin0/ha-mcp-server",
                "license": "AGPL-3.0",
                "trust_note": "متقدم وخطير نسبيًا: الخدمة تربط 0.0.0.0 وتملك قدرات منزلية حساسة. استخدم MCP_SECRET قويًا، واحجب المنفذ عن الشبكة، واضبط MCP_ENABLE_PHYSICAL_SECURITY=false قبل الربط. الترخيص AGPL-3.0 ويجب مراجعته قبل توزيع نسخة معدلة.",
                "action_label": "تجهيز اتصال المنزل",
                "action": lambda _checked=False: configure_mcp_template(
                    "home_assistant",
                    "Home Assistant",
                    "http://127.0.0.1:47821/",
                    "VEIO_HOME_ASSISTANT_TOKEN",
                    "جهّز HA_URL وHA_TOKEN وMCP_SECRET وMCP_PORT=47821 في خدمة Home Assistant MCP. ينقل الخادم عمليات التحكم إلى Home Assistant.",
                    "المصدر يربط 0.0.0.0 افتراضيًا؛ احجب الاتصالات الواردة بجدار حماية Windows. عطّل أدوات lock/alarm بوضع MCP_ENABLE_PHYSICAL_SECURITY=false قبل الاستخدام.",
                ),
                "tags": ["home", "smart-home", "home-assistant", "lights", "climate", "automation"],
                "enabled": True,
            },
            {
                "title": "Mealie — الوصفات والتسوق",
                "icon": "♨",
                "category": "food",
                "category_label": "وجبات وقوائم مشتريات",
                "short_description": "حفظ الوصفات، تنظيم خطط الوجبات، وإعداد قوائم مشتريات الطعام.",
                "description": "mgummich/mcp-mealie (MIT) يوفر أدوات عملية لـMealie، لكن README الحالي يذكر أن النقل المدعوم هو STDIO فقط.",
                "url": "https://github.com/mgummich/mcp-mealie",
                "license": "MIT",
                "trust_note": "مرجع موثوق المصدر لكنه غير قابل للتوصيل مباشرةً الآن؛ عميل VEIO الحالي يدعم Streamable HTTP ولا يشغّل خوادم STDIO. لم أضع زر اتصال وهميًا.",
                "action_label": "عرض مشروع Mealie",
                "action": lambda _checked=False: _open_source_url("https://github.com/mgummich/mcp-mealie"),
                "tags": ["food", "recipes", "meal-planning", "shopping-list", "mealie"],
                "enabled": True,
            },
            {
                "title": "GitHub — المستودعات والقضايا",
                "icon": "⌘",
                "category": "development",
                "category_label": "تطوير وإدارة المشاريع",
                "short_description": "استعرض المستودعات والفروع والملفات والقضايا وطلبات الدمج من داخل LUNA.",
                "description": "يستخدم عميل GitHub الأصلي في modules/core/luna_integrations.py. النطاق الحالي للقراءة فقط، ويتطلب GITHUB_TOKEN مع صلاحيات Metadata وContents وIssues وPull requests للقراءة.",
                "url": "https://github.com/github/github-mcp-server",
                "license": "عميل GitHub الأصلي في VEIO؛ مرجع GitHub MCP Server الرسمي MIT.",
                "trust_note": "لا يكتب ملفات ولا يدمج Pull Requests من هذه البطاقة. استخدم Fine-grained token للقراءة فقط واحفظه في GITHUB_TOKEN خارج integrations.json.",
                "action_label": "متطلبات الربط",
                "action": open_github_native_setup,
                "tags": ["github", "git", "repositories", "issues", "pull-requests", "development"],
                "enabled": True,
            },
            {
                "title": "Google Calendar — قراءة فقط",
                "icon": "31",
                "category": "productivity",
                "category_label": "تقويم ومواعيد",
                "short_description": "اعرض أحداث التقويم الأساسي والفترة القادمة من غير إنشاء أو تعديل مواعيد.",
                "description": "تكامل Google Calendar الأصلي الموجود في IntegrationHub؛ OAuth Desktop App وGoogle Calendar API، مع نطاق calendar.readonly فقط وموافقة شبكة لكل قراءة.",
                "url": "https://developers.google.com/calendar/api",
                "license": "عميل Google API اختياري؛ لا توجد مكتبة واجهات إضافية.",
                "trust_note": "قراءة فقط. ملف OAuth يبقى خارج المستودع، وملف token محفوظ محليًا. لا توجد عمليات إرسال أو تعديل أو حذف أحداث.",
                "action_label": "تجهيز Google Calendar",
                "action": open_google_calendar_setup,
                "tags": ["google", "calendar", "events", "schedule", "oauth", "read-only"],
                "enabled": True,
            },
            {
                "title": "Firecrawl — بحث واستخراج الويب",
                "icon": "🔥",
                "category": "web",
                "category_label": "بحث وبيانات ويب",
                "short_description": "ابحث في الويب، اقرأ الصفحات واستخرج محتواها المنظم ليتحقق LUNA من المصادر.",
                "description": "الخادم الرسمي firecrawl/firecrawl-mcp-server (MIT) يوفّر Hosted Streamable HTTP على https://mcp.firecrawl.dev/v2/mcp. الخطة المجانية بلا مفتاح تتيح firecrawl_search وfirecrawl_scrape وfirecrawl_parse مع حدود استخدام.",
                "url": "https://github.com/firecrawl/firecrawl-mcp-server",
                "license": "MIT",
                "trust_note": "يُرسل عنوان الصفحة والطلب إلى Firecrawl. ابدأ بالوصول المجاني المحدود بلا API key؛ الأدوات الأوسع تحتاج حسابًا ومفتاحًا، وOAuth hosted لا يدعمه VEIO حاليًا. كل نداء يحتاج موافقة الشبكة.",
                "action_label": "إضافة Firecrawl",
                "action": lambda _checked=False: configure_mcp_template(
                    "firecrawl",
                    "Firecrawl",
                    "https://mcp.firecrawl.dev/v2/mcp",
                    "",
                    "هذا اتصال Hosted مجاني محدود بلا مفتاح: Search وScrape وParse. استخدمه أولًا من غير بيانات اعتماد. الأدوات الإضافية تحتاج API key أو OAuth؛ OAuth غير متاح حاليًا داخل VEIO.",
                    "تحقق من نطاق mcp.firecrawl.dev. لا ترسل صفحات تحتوي معلومات خاصة أو جلسات تسجيل دخول. وافق على كل عملية شبكة عند استخدامها.",
                ),
                "tags": ["firecrawl", "web", "search", "scrape", "extract", "research"],
                "enabled": True,
            },
            {
                "title": "Microsoft Outlook — البريد والتقويم",
                "icon": "O",
                "category": "communication",
                "category_label": "بريد وتقويم ومهام",
                "short_description": "اجمع رسائل Outlook ومواعيده وجهات الاتصال وTo Do في تكامل واحد.",
                "description": "المشروع المجتمعي mpalermiti/outlook-mcp (MIT) مستقر ويعمل على Python 3.10+. يوفّر Streamable HTTP محليًا على 127.0.0.1:8000/mcp بعد تشغيل الخدمة منفصلًا. يدعم حسابات Outlook.com وHotmail وLive الشخصية فقط.",
                "url": "https://github.com/mpalermiti/outlook-mcp",
                "license": "MIT",
                "trust_note": "فعّل read_only=true في ~/.outlook-mcp/config.json. انتبه: هذا يقيد الأدوات لكنه لا يقلل صلاحيات OAuth التي يطلبها التطبيق افتراضيًا؛ أول موافقة قد تطلب صلاحيات قراءة وكتابة. المشروع غير تابع لمايكروسوفت. خزّن OUTLOOK_MCP_HTTP_TOKEN في متغير بيئة VEIO_OUTLOOK_MCP_HTTP_TOKEN.",
                "action_label": "تجهيز اتصال Outlook",
                "action": lambda _checked=False: configure_mcp_template(
                    "outlook_personal",
                    "Outlook الشخصي",
                    "http://127.0.0.1:8000/mcp",
                    "VEIO_OUTLOOK_MCP_HTTP_TOKEN",
                    "ثبّت الخدمة منفصلة: pipx install outlook-graph-mcp. أنشئ ~/.outlook-mcp/config.json يتضمن client_id وtenant_id=consumers وtimezone وread_only=true. نفّذ outlook-mcp auth ثم شغّل الخدمة بمتغيرات OUTLOOK_MCP_TRANSPORT=streamable-http وOUTLOOK_MCP_HTTP_HOST=127.0.0.1 وOUTLOOK_MCP_HTTP_PORT=8000. أنشئ الرمز بـpython -c 'import secrets; print(secrets.token_urlsafe(32))' وضعه في OUTLOOK_MCP_HTTP_TOKEN ثم outlook-mcp serve. يجب أن تكون قيمة VEIO_OUTLOOK_MCP_HTTP_TOKEN هي نفس الرمز.",
                    "اقصر الخدمة على 127.0.0.1. read_only=true يمنع أدوات الكتابة لكنه لا يحد وحده من OAuth scopes؛ راجع شاشة موافقة Microsoft بعناية. المشروع مخصص للحسابات الشخصية فقط وليس حسابات Microsoft 365 للعمل أو الدراسة.",
                ),
                "tags": ["outlook", "microsoft", "email", "calendar", "contacts", "todo", "mcp"],
                "enabled": True,
            },
            {
                "title": "Supabase Local — قواعد البيانات",
                "icon": "⚡",
                "category": "database",
                "category_label": "قواعد بيانات وتطوير",
                "short_description": "اربط مشروع Supabase المحلي لفحص المخطط والجداول والسجلات وسجلات التشغيل.",
                "description": "الخادم الرسمي supabase/mcp يوفّر MCP محليًا عبر Supabase CLI على http://127.0.0.1:54321/mcp. مسار CLI يقدم مجموعة أدوات محدودة ولا يستخدم OAuth 2.1.",
                "url": "https://github.com/supabase/mcp",
                "license": "Apache-2.0",
                "trust_note": "هذا اتصال محلي فقط. بيانات قواعد البيانات حساسة؛ ابدأ ببيئة تطوير غير إنتاجية، واستخدم سياسات قراءة فقط/صلاحيات محدودة من قاعدة البيانات نفسها قبل السماح بأدوات التغيير.",
                "action_label": "إضافة Supabase المحلي",
                "action": lambda _checked=False: configure_mcp_template(
                    "supabase_local",
                    "Supabase Local",
                    "http://127.0.0.1:54321/mcp",
                    "",
                    "ثبّت Supabase CLI وسجّل الدخول ثم شغّل مشروع تطوير محليًا بـsupabase start. خدمة MCP المحلية تظهر على http://127.0.0.1:54321/mcp. نسخة CLI تعطي مجموعة أدوات محدودة ولا تدعم OAuth 2.1؛ لا تستخدمها مع قاعدة إنتاج.",
                    "ابقَ على 127.0.0.1 فقط. راجع صلاحيات قاعدة البيانات وRLS، وابدأ بمشروع تجريبي غير إنتاجي. عمليات الأدوات تمر عبر موافقات VEIO المركزية.",
                ),
                "tags": ["supabase", "database", "postgres", "sql", "backend", "local"],
                "enabled": True,
            },
            {
                "title": "Figma Desktop — معاينة التصاميم",
                "icon": "F",
                "category": "design",
                "category_label": "تصميم وواجهات",
                "short_description": "دع LUNA تقرأ سياق ملفات Figma والتصميمات المفتوحة على جهازك.",
                "description": "خادم Figma Desktop المحلي يعمل من تطبيق Figma نفسه على http://127.0.0.1:3845/mcp. يحتاج Dev أو Full seat وخطة مدفوعة مناسبة. النسخة المكتبية لا تدعم الكتابة على الـCanvas ولا إرسال UI إلى Figma.",
                "url": "https://developers.figma.com/docs/figma-mcp-server/",
                "license": "خدمة Figma المدمجة؛ لا يتم نسخ runtime خارجي.",
                "trust_note": "اتصال محلي فقط. افتح ملف تصميم في تطبيق Figma، فعّل Dev Mode ثم Enable desktop MCP server. راجع ما يراه المساعد من الملف، ولا تضع ملفات خاصة في سياق لم توافق عليه.",
                "action_label": "تجهيز Figma Desktop",
                "action": lambda _checked=False: configure_mcp_template(
                    "figma_desktop",
                    "Figma Desktop",
                    "http://127.0.0.1:3845/mcp",
                    "",
                    "افتح تطبيق Figma Desktop وملف Design، انتقل إلى Dev Mode باستخدام Shift+D، ثم فعّل Enable desktop MCP server من لوحة MCP. بعد ظهور تأكيد تشغيل الخادم، أضف العنوان المحلي.",
                    "يبقى العنوان على 127.0.0.1 فقط. خادم Desktop للمعاينة واستخراج السياق؛ لا يدعم الكتابة على Canvas أو إرسال UI إلى Figma.",
                ),
                "tags": ["figma", "design", "ui", "ux", "desktop", "local", "mcp"],
                "enabled": True,
            },
            {
                "title": "Linear — المشاريع والمهام",
                "icon": "L",
                "category": "productivity",
                "category_label": "إدارة المشاريع والمهام",
                "short_description": "ابحث في الفرق والمشاريع والتذاكر والتعليقات من مساحة Linear.",
                "description": "خادم Linear Hosted الرسمي يستخدم Streamable HTTP على https://mcp.linear.app/mcp/readonly، ويدعم API Key بصلاحية Read فقط في ترويسة Bearer؛ لا يحتاج OAuth عند استخدام المفتاح.",
                "url": "https://linear.app/docs/mcp",
                "license": "خدمة Linear الرسمية؛ لا يتم نسخ خادم خارجي.",
                "trust_note": "ابدأ بمفتاح API محدود بصلاحية Read فقط. استخدم /readonly الذي يعرض أدوات القراءة وحدها. VEIO لا يحفظ قيمة المفتاح داخل integrations.json ولا ينفذ تعديلًا أو إنشاء تذكرة من هذا الاتصال.",
                "action_label": "إضافة Linear للقراءة",
                "action": lambda _checked=False: configure_mcp_template(
                    "linear",
                    "Linear — قراءة فقط",
                    "https://mcp.linear.app/mcp/readonly",
                    "VEIO_LINEAR_READONLY_TOKEN",
                    "أنشئ API Key في Linear بصلاحية Read فقط، ثم احفظ قيمته في متغير البيئة VEIO_LINEAR_READONLY_TOKEN قبل تشغيل VEIO. لا تستخدم مفتاحًا بصلاحية Write.",
                    "مسار /readonly يعرض أدوات القراءة فقط. لا تستخدم endpoint العام /mcp إذا أردت ضمان منع الكتابة.",
                ),
                "tags": ["linear", "issues", "projects", "teams", "tasks", "read-only", "mcp"],
                "enabled": True,
            },
            {
                "title": "Atlassian — Jira وConfluence",
                "icon": "A",
                "category": "development",
                "category_label": "تطوير وإدارة العمل",
                "short_description": "ابحث في Jira وConfluence وBitbucket وLoom من خادم Atlassian الرسمي.",
                "description": "الخادم الرسمي atlassian/atlassian-mcp-server (Apache-2.0) يستخدم https://mcp.atlassian.com/v2/mcp. يدعم OAuth 2.1 أو API Tokens؛ التوكن الشخصي يستخدم Authorization: Basic مع base64(email:api_token) إذا سمح مسؤول المؤسسة.",
                "url": "https://github.com/atlassian/atlassian-mcp-server",
                "license": "Apache-2.0",
                "trust_note": "API token قد يمنح نفس صلاحيات مستخدم Atlassian. اطلب أقل scopes ممكنة وابدأ بصلاحيات قراءة فقط، وتأكد أن مسؤول المؤسسة فعّل مصادقة API token. لا تستخدم مفتاح خدمة واسع الصلاحيات.",
                "action_label": "تجهيز Atlassian",
                "action": lambda _checked=False: configure_mcp_template(
                    "atlassian",
                    "Atlassian",
                    "https://mcp.atlassian.com/v2/mcp",
                    "VEIO_ATLASSIAN_BASIC_TOKEN",
                    "أنشئ Personal API Token بالـscopes التي تحتاجها فقط. حوّل النص email:api_token إلى Base64 باستخدام PowerShell: [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes('email:api_token')). ضع ناتج Base64 فقط في VEIO_ATLASSIAN_BASIC_TOKEN. يجب أن يكون مسؤول المؤسسة قد فعّل API-token authentication.",
                    "الترويسة ستُرسل بصيغة Basic. لا تضع البريد أو التوكن الخام داخل integrations.json؛ لا تسمح بعمليات كتابة ما لم تطلبها وتوافق عليها صراحة.",
                    key_prefix_value="Basic ",
                ),
                "tags": ["atlassian", "jira", "confluence", "bitbucket", "loom", "projects", "mcp"],
                "enabled": True,
            },
            {
                "title": "Slack — الرسائل والقنوات (OAuth)",
                "icon": "S",
                "category": "communication",
                "category_label": "تواصل وفِرق",
                "short_description": "اربط مساحة Slack عبر OAuth 2.1 + PKCE، وابدأ بصلاحيات قراءة فقط.",
                "description": "خادم Slack الرسمي على https://mcp.slack.com/mcp يستخدم Streamable HTTP وOAuth confidential. Metadata الرسمية تعلن S256 وclient_secret_post، ولا تدعم Dynamic Client Registration.",
                "url": "https://docs.slack.dev/ai/slack-mcp-server/",
                "license": "خدمة Slack الرسمية.",
                "trust_note": "يتطلب Internal App أو Marketplace-published App؛ التطبيقات غير المدرجة لا يسمح لها باستخدام MCP. أضف Redirect URL http://127.0.0.1:8765/oauth/callback في Slack App، واحفظ Client ID وClient Secret في متغيري البيئة المحددين فقط. النطاقات الافتراضية هنا للقراءة فقط؛ لا تطلب chat:write أو صلاحيات تحرير إلا بعد مراجعتها. كل اتصال وأداة يمران بموافقة VEIO.",
                "action_label": "تجهيز OAuth لـSlack",
                "action": lambda _checked=False: configure_mcp_template(
                    "slack",
                    "Slack OAuth — قراءة فقط",
                    "https://mcp.slack.com/mcp",
                    "",
                    "أنشئ Slack App داخليًا لمساحة عملك أو استخدم تطبيقًا منشورًا في Slack Marketplace. في OAuth & Permissions أضف Redirect URL: http://127.0.0.1:8765/oauth/callback. انسخ Client ID إلى VEIO_SLACK_OAUTH_CLIENT_ID وClient Secret إلى VEIO_SLACK_OAUTH_CLIENT_SECRET في ملف .env الخاص بك، ثم أعد تشغيل VEIO. لا تلصق أي قيمة سرية داخل المتجر. بعد إضافة الإعداد، اختر الخادم واضغط تسجيل الدخول/الاتصال لفتح موافقة Slack في المتصفح.",
                    "يبدأ القالب بصلاحيات قراءة فقط للرسائل والقنوات والبحث والملفات والملفات الشخصية. لا توجد صلاحيات إرسال أو تعديل في النطاقات الافتراضية. يمكن لمسؤول مساحة العمل مراجعة التطبيق والموافقة عليه أو رفضه؛ التطبيقات غير المدرجة وغير المنشورة غير مؤهلة لخادم MCP. تأكد أيضًا من تفعيل settings.is_mcp_enabled: true في App Manifest الخاص بتطبيق Slack.",
                    oauth_enabled_value=True,
                    oauth_client_id_env_value="VEIO_SLACK_OAUTH_CLIENT_ID",
                    oauth_client_secret_env_value="VEIO_SLACK_OAUTH_CLIENT_SECRET",
                    oauth_scope_value="channels:history channels:read files:read groups:history groups:read im:history im:read mpim:history mpim:read search:read.files search:read.im search:read.mpim search:read.private search:read.public search:read.users users:read users:read.email",
                    oauth_auth_method_value="client_secret_post",
                ),
                "tags": ["slack", "chat", "messages", "channels", "files", "oauth", "pkce", "mcp"],
                "enabled": True,
            },
            {
                "title": "Slack Developer Skills — ست مهارات",
                "icon": "✦",
                "category": "skills",
                "category_label": "مهارات مطوري Slack",
                "short_description": "استكشف ست مهارات رسمية للرسائل والبحث وWeb API وCLI وإنشاء التطبيقات وBlock Kit.",
                "description": "المصدر الرسمي slackapi/slack-skills-plugin من Slack Technologies بترخيص MIT. يستخدم محمّل Agent Skills الحالي؛ لا يثبّت خادم Slack أو يطلب OAuth.",
                "url": "https://github.com/slackapi/slack-skills-plugin",
                "license": "MIT",
                "trust_note": "المهارات تعليمات غير تنفيذية. اختر كل مهارة وراجع ملفاتها ونتيجة فحص الأمان قبل التثبيت. تثبيت المهارات لا يربط مساحة Slack ولا يمنحها صلاحية إرسال رسائل.",
                "action_label": "استكشف مهارات Slack",
                "action": open_slack_skills_discovery,
                "tags": ["slack", "skills", "messaging", "search", "api", "cli", "block-kit"],
                "enabled": True,
            },
            {
                "title": "اكتشاف خوادم MCP من GitHub",
                "icon": "⌕",
                "category": "mcp",
                "category_label": "اكتشاف موصلات جديدة",
                "short_description": "ابحث في المستودعات العامة عن خوادم MCP حسب التطبيق أو المهمة أو نوع الخدمة.",
                "description": "يستخدم GitHub Search API ويعرض اسم المستودع والوصف والنجوم والترخيص والفرع الافتراضي. لا يفك أو يشغّل ملفات المشروع ولا يضيف عنوانًا قبل مراجعة README.",
                "url": "https://github.com/mcpHQ/awesome-mcp-servers",
                "license": "GitHub Search API؛ تراخيص كل مستودع تختلف.",
                "trust_note": "النجوم ليست ضمان جودة. افحص الناشر والترخيص وطريقة النقل ومتطلبات Node/Python وإصدارات MCP، ولا تستخدم عناوين غير موثوقة أو بيانات اعتماد مضمنة.",
                "action_label": "ابحث في GitHub",
                "action": open_mcp_discovery,
                "tags": ["mcp", "github", "discover", "servers", "connectors", "integrations"],
                "enabled": True,
            },
            {
                "title": "Discord — القنوات والمجتمعات",
                "icon": "D",
                "category": "communication",
                "category_label": "تواصل ومجتمعات",
                "short_description": "اربط بوت Discord المحلي لقراءة القنوات والرسائل وإدارة التفاعل ضمن صلاحيات البوت.",
                "description": "المشروع المجتمعي SaseQ/discord-mcp (MIT) يعمل عبر Streamable HTTP على 127.0.0.1:8085/mcp بعد تشغيل Docker محليًا. يحتاج Discord Bot Token وGuild ID اختياريًا.",
                "url": "https://github.com/SaseQ/discord-mcp",
                "license": "MIT",
                "trust_note": "الخادم يحتوي أدوات كتابة وإدارة قنوات وأدوار ودعوات؛ أنشئ بوتًا منفصلًا بصلاحيات الحد الأدنى، ولا تمنحه Administrator. لا يوفّر خادم MCP مصادقة HTTP داخلية؛ اربط Docker بالمضيف على 127.0.0.1 فقط بصيغة -p 127.0.0.1:8085:8085. كل نداء يمر بموافقات VEIO.",
                "action_label": "إعداد Discord محليًا",
                "action": lambda _checked=False: configure_mcp_template(
                    "discord_local",
                    "Discord Local",
                    "http://127.0.0.1:8085/mcp",
                    "",
                    "أنشئ Discord Application وبوتًا منفصلًا، وفعّل فقط Server Members/Message Content intents التي تحتاجها. شغّل مشروع https://github.com/SaseQ/discord-mcp بوضع HTTP داخل Docker. استخدم النشر المحلي فقط: -p 127.0.0.1:8085:8085، وضع DISCORD_TOKEN داخل بيئة حاوية الخادم، ولا ترسله إلى VEIO. DISCORD_GUILD_ID اختياري.",
                    "المشروع مجتمعي وليس خادمًا رسميًا من Discord. نقطة MCP لا تملك مصادقة HTTP داخلية، لذلك لا تعرضها على LAN أو الإنترنت. صلاحيات البوت تحدد ما يمكنه فعله؛ تجنب Administrator وراجع كل أداة كتابة/إدارة قبل الموافقة.",
                ),
                "tags": ["discord", "chat", "community", "bot", "channels", "messages", "mcp"],
                "enabled": True,
            },
            {
                "title": "Telegram — رسائلك ومحادثاتك",
                "icon": "T",
                "category": "communication",
                "category_label": "رسائل ومحادثات",
                "short_description": "ابحث في محادثات Telegram واقرأ الرسائل والجهات من وضع قراءة فقط على خادم محلي محمي.",
                "description": "المشروع المجتمعي safra36/telegram-mcp-server (MIT، Node.js 20+) يعمل عبر Streamable HTTP مع Bearer token. يبدأ بوضع read-only ويخفي أدوات الكتابة؛ لكنه يعمل بحساب Telegram الشخصي وليس Bot.",
                "url": "https://github.com/safra36/telegram-mcp-server",
                "license": "MIT",
                "trust_note": "جلسة Telegram ملف يمنح وصولًا كاملًا للحساب؛ تعامل معه ككلمة مرور ولا ترفعه إلى Git أو سحابة. ثبّت وضع read-only، اربط HTTP على 127.0.0.1 فقط، استخدم Bearer token بطول 16 حرفًا على الأقل، واترك allowlists الكتابة والحذف والإدارة فارغة. القراءة تكشف محتوى محادثاتك للمساعد بعد موافقتك.",
                "action_label": "تجهيز Telegram قراءة فقط",
                "action": lambda _checked=False: configure_mcp_template(
                    "telegram_local",
                    "Telegram Local — Read-only",
                    "http://127.0.0.1:3002/mcp",
                    "VEIO_TELEGRAM_HTTP_TOKEN",
                    "ثبّت الخدمة منفصلة: npm install -g @safra36/telegram-mcp-server. أنشئ تطبيق Telegram في https://my.telegram.org/apps وخذ api_id وapi_hash. أعدّ TG_API_ID وTG_API_HASH وTG_SESSION محليًا، واجعل TG_MODE=read-only. سجّل الدخول مرة واحدة بـtelegram-mcp-server login. لتشغيل HTTP عيّن TG_HTTP_HOST=127.0.0.1 وTG_HTTP_PORT=3002 وTG_HTTP_TOKEN=<secret>؛ الرمز يجب أن يكون 16 حرفًا على الأقل، ثم ابدأ telegram-mcp-server start. يجب أن تطابق قيمة VEIO_TELEGRAM_HTTP_TOKEN الرمز نفسه.",
                    "هذا عميل حساب شخصي وليس بوت. ملف TG_SESSION يمنح وصولًا للحساب كله؛ خزّنه محليًا فقط ولا ترفعه إلى Git أو OneDrive/Drive. ابدأ read-only، ولا تضف allowlists send/delete/admin. إبقاء الخادم على 127.0.0.1 وBearer token إلزامي.",
                ),
                "tags": ["telegram", "messages", "chats", "contacts", "read-only", "local", "mcp"],
                "enabled": True,
            },
            {
                "title": "Trello — اللوحات والمهام",
                "icon": "T",
                "category": "productivity",
                "category_label": "مشاريع ولوحات مهام",
                "short_description": "إدارة لوحات Trello والقوائم والبطاقات وقوائم التحقق من خادم Atlassian الرسمي.",
                "description": "المشروع الرسمي atlassian/trello-mcp-server (Apache-2.0) مستضاف على سحابة Atlassian ويستخدم OAuth 2.0. لا يدعم Personal API Tokens لمصادقة MCP.",
                "url": "https://github.com/atlassian/trello-mcp-server",
                "license": "Apache-2.0",
                "trust_note": "الخادم قد ينشئ ويعدل اللوحات والبطاقات؛ لا يوجد OAuth 2.0 client flow داخل VEIO بعد. لا يمكن ربطه باستخدام API token أو ترويسة Basic. البطاقة ستظل مقفولة إلى أن نكمل OAuth مع عرض نطاق الموافقة.",
                "action_label": "بانتظار OAuth 2.0",
                "action": lambda: None,
                "tags": ["trello", "boards", "tasks", "kanban", "atlassian", "oauth"],
                "enabled": False,
                "disabled_reason": "Trello MCP الرسمي يدعم OAuth 2.0 فقط؛ لا يدعم API token، وعميل VEIO يحتاج OAuth.",
            },
            {
                "title": "WhatsApp — الرسائل والوسائط",
                "icon": "W",
                "category": "communication",
                "category_label": "تواصل ورسائل",
                "short_description": "مصدر مجتمع لتكامل WhatsApp عبر QR ورسائل ووسائط Streamable HTTP.",
                "description": "المشروع loglux/whatsapp-mcp-stream (MIT) يستخدم Baileys، ويوفر لوحة QR وواجهة إدارة وخادم MCP على /mcp؛ لكنه لا يوفّر مصادقة مدمجة لخادم MCP.",
                "url": "https://github.com/loglux/whatsapp-mcp-stream",
                "license": "MIT",
                "trust_note": "مرفوض التفعيل حاليًا: README يصرّح أن built-in authentication غير موجود. الرمز الاختياري يحمي الرفع فقط وليس نقطة MCP. يلزم بوابة مصادقة مستقلة مُدققة، حماية لوحة الإدارة والوسائط، ومراجعة شروط WhatsApp قبل إضافة اتصال.",
                "action_label": "موقوف لأسباب أمنية",
                "action": lambda: None,
                "tags": ["whatsapp", "messages", "media", "qr", "baileys", "security"],
                "enabled": False,
                "disabled_reason": "خادم MCP لا يوفّر مصادقة داخلية؛ لا نضيف عنوانًا قابلًا للاتصال قبل بوابة مصادقة آمنة.",
            },
            {
                "title": "Notion — الصفحات وقواعد المعرفة (OAuth)",
                "icon": "N",
                "category": "productivity",
                "category_label": "ملاحظات وإنتاجية",
                "short_description": "اربط مساحة Notion الرسمية بتسجيل دخول OAuth وPKCE دون وضع مفاتيح API في الملفات.",
                "description": "خادم Notion Hosted الرسمي على https://mcp.notion.com/mcp يدعم Streamable HTTP وOAuth Authorization Code مع PKCE وDynamic Client Registration وتحديث الرموز. يستخدم VEIO تدفق OAuth من MCP Python SDK الرسمي.",
                "url": "https://github.com/makenotion/notion-cookbook/blob/main/docs/mcp-client-integration.md",
                "license": "خدمة Notion الرسمية؛ دليل التكامل من Notion Cookbook.",
                "trust_note": "اتصال Notion يطلب موافقتك في المتصفح، ثم يمنح المساعد فقط الوصول الذي توافق عليه داخل مساحة Notion. ابدأ بربط مساحة تجريبية ومراجعة صلاحيات القراءة والكتابة قبل استخدام بياناتك الأساسية. كل استدعاء أداة يظل خاضعًا لموافقة VEIO المركزية.",
                "action_label": "تجهيز اتصال Notion",
                "action": lambda _checked=False: configure_mcp_template(
                    "notion",
                    "Notion — OAuth",
                    "https://mcp.notion.com/mcp",
                    "",
                    "اضغط «إضافة الخادم» لحفظ إعداد Notion. اختر الخادم من القائمة ثم اضغط «تسجيل الدخول / الاتصال». يدعم خادم Notion الرسمي تسجيل العميل ديناميكيًا؛ لا تحتاج إلى Client ID أو Client Secret يدويًا. سيُفتح متصفحك لإكمال موافقة Notion، وبعدها يعرض VEIO الأدوات المتاحة.",
                    "يبدأ الاتصال بتفويض OAuth من Notion. راجع مساحة العمل والحساب والصلاحيات التي تعرضها صفحة الموافقة قبل القبول. استخدم مساحة تجريبية أولًا، وراجع كل أداة قبل منح موافقة VEIO على تنفيذها.",
                    oauth_enabled_value=True,
                    oauth_auth_method_value="none",
                ),
                "tags": ["notion", "notes", "knowledge", "workspace", "oauth", "pkce", "mcp"],
                "enabled": True,
            },
            {
                "title": "Vercel — المشاريع والنشر",
                "icon": "▲",
                "category": "development",
                "category_label": "تطوير ونشر التطبيقات",
                "short_description": "استكشف مشاريع Vercel وافحص سجلات النشر والوثائق من مساعدك.",
                "description": "خادم Vercel MCP الرسمي متاح على https://mcp.vercel.com ويستخدم OAuth. Vercel يقصر الاتصال على عملاء راجعتهم ووافقت عليهم؛ VEIO ليس ضمن قائمة العملاء المدعومة التي راجعناها.",
                "url": "https://vercel.com/docs/agent-resources/vercel-mcp",
                "license": "خدمة Vercel الرسمية؛ Beta.",
                "trust_note": "لا يمكن اعتبار إضافة URL وحدها اتصالًا صالحًا. يلزم اعتماد VEIO كعميل مدعوم وإكمال OAuth قبل التفعيل. موافقة الحساب تمنح المساعد صلاحيات حساب Vercel نفسه.",
                "action_label": "يتطلب اعتماد العميل وOAuth",
                "action": lambda: None,
                "tags": ["vercel", "deploy", "hosting", "logs", "projects", "oauth"],
                "enabled": False,
                "disabled_reason": "Vercel MCP يتطلب OAuth وعميلًا معتمدًا من Vercel؛ غير متاح حاليًا لعميل VEIO.",
            },
            {
                "title": "Remote Desktop Commander",
                "icon": "▣",
                "category": "desktop",
                "category_label": "التحكم في الكمبيوتر",
                "short_description": "اربط جهازك بمساعدك للوصول عن بُعد إلى الملفات والطرفية والعمليات.",
                "description": "الخدمة المستضافة beta على https://mcp.desktopcommander.app/mcp تستخدم OAuth 2.0 PKCE وتطبيقًا محليًا مقترنًا بالجهاز. مستودع GitHub المنشور يحتوي الوثائق والـmanifests فقط؛ تنفيذ الخدمة المستضافة ليس مفتوح المصدر.",
                "url": "https://github.com/desktop-commander/remote-desktop-commander",
                "license": "MIT للوثائق والـmanifests فقط؛ خدمة الاستضافة نفسها proprietary.",
                "trust_note": "الخدمة تمنح المساعد نفس صلاحيات حساب المستخدم على الملفات والطرفية وتشغيل الأوامر. لا نفعّلها حتى نوفر OAuth PKCE وحدود صلاحيات مستقلة ومراجعة جهاز واضح؛ أدوات VEIO المحلية تظل المسار الحالي.",
                "action_label": "يتطلب OAuth وحدود صلاحيات",
                "action": lambda: None,
                "tags": ["remote-desktop", "desktop-commander", "computer", "terminal", "files", "oauth"],
                "enabled": False,
                "disabled_reason": "OAuth PKCE والاقتران بالجهاز غير مدعومين بعد، كما أن التنفيذ المستضاف ليس مفتوح المصدر.",
            },
            {
                "title": "Shop MCP — كتالوج وتسوق",
                "icon": "🛍",
                "category": "shopping",
                "category_label": "تسوق وتجارة إلكترونية",
                "short_description": "ابحث في كتالوج منتجات Shopify وأنشئ سلة وتسوقًا من خلال Shop.",
                "description": "Shop MCP الرسمي يعمل على https://mcp.shop.com/ بلا مفتاح للبحث، لكنه يحتاج OAuth لربط حساب Shop ويشترط إصدار MCP 2026-07-28. عميل VEIO الحالي يعلن 2025-03-26 ولا يملك OAuth PKCE.",
                "url": "https://github.com/Shopify/shop",
                "license": "Shop MCP الرسمي؛ مستودع Shopify/shop مفتوح المصدر.",
                "trust_note": "لم نفعّل الشراء أو Checkout. التفعيل مستقبلًا يحتاج ترقية MCP وOAuth وموافقة شراء منفصلة تعرض السلة والإجمالي والشحن قبل أي دفع.",
                "action_label": "يتطلب ترقية MCP وOAuth",
                "action": lambda: None,
                "tags": ["shopify", "shop", "commerce", "catalog", "checkout", "oauth"],
                "enabled": False,
                "disabled_reason": "Shop MCP يحتاج MCP 2026-07-28 وOAuth، وهما غير متاحين في عميل VEIO الحالي.",
            },
            {
                "title": "TinyFish — أتمتة الويب",
                "icon": "🐟",
                "category": "web",
                "category_label": "بحث وتصفح آلي",
                "short_description": "بحث وجلب صفحات وأتمتة خطوات الويب مع تقارير تقدم.",
                "description": "المصدر tinyfish-io/tinyfish-mcp-server يوفّر proxy محليًا على 127.0.0.1:3711/mcp، لكنه ما زال prerelease ويتطلب Node.js 22+ ومفتاح TinyFish API في وضع المفتاح المحلي.",
                "url": "https://github.com/tinyfish-io/tinyfish-mcp-server",
                "license": "MIT",
                "trust_note": "لم أفعّله تلقائيًا بسبب حالة prerelease ومتطلبات Node 22 وإرسال عمليات الويب إلى خدمة TinyFish. VEIO لديه أصلًا متصفحًا معزولًا؛ يمكن إعادة تقييم TinyFish بعد استقرار الحزمة ومراجعة الأذونات.",
                "action_label": "بانتظار إصدار مستقر",
                "action": lambda: None,
                "tags": ["tinyfish", "browser", "web", "automation", "search", "node"],
                "enabled": False,
                "disabled_reason": "المشروع prerelease، ويحتاج Node.js 22+ وخادم proxy محليًا.",
            },
            {
                "title": "Todoist — المهام والمشروعات",
                "icon": "✓",
                "category": "daily",
                "category_label": "إدارة المهام",
                "short_description": "أضف المهام وابحث عنها وحدّثها وأكملها ونظّم مشروعاتك من داخل LUNA.",
                "description": "الخادم الرسمي من Todoist على https://ai.todoist.net/mcp يعمل عبر Streamable HTTP وOAuth. المصدر todoist/todoist-mcp مفتوح بترخيص MIT، ويقدم أيضًا مهارات MCP وتطبيقات تفاعلية.",
                "url": "https://github.com/todoist/todoist-mcp",
                "license": "MIT",
                "trust_note": "هذا تكامل رسمي يقرأ ويغيّر مهام ومشروعات حسابك. وافق على حساب Todoist الصحيح، وابدأ بمشروع تجريبي. كل استدعاء أداة يمر عبر موافقة VEIO المركزية؛ لا توجد صلاحيات قراءة فقط معلنة في الخادم الرسمي.",
                "action_label": "تجهيز اتصال Todoist",
                "action": lambda _checked=False: configure_mcp_template(
                    "todoist",
                    "Todoist الرسمي",
                    "https://ai.todoist.net/mcp",
                    "",
                    "الخادم مستضاف رسميًا ولا تحتاج إلى تثبيت أو تشغيل خدمة محلية. اضغط «إضافة الخادم» ثم اختر todoist من القائمة واضغط «تسجيل الدخول / الاتصال». سيفتح VEIO متصفحك لموافقة OAuth مع Todoist.",
                    "الخادم يستطيع قراءة وتغيير المهام والمشروعات. راجع الحساب الذي يظهر في شاشة الموافقة، واستخدم مشروعًا تجريبيًا عند اختبار الإنشاء والتعديل والحذف.",
                    oauth_enabled_value=True,
                    oauth_auth_method_value="none",
                ),
                "tags": ["todoist", "tasks", "projects", "productivity", "reminders", "oauth", "mcp"],
                "enabled": True,
            },
            {
                "title": "Microsoft 365 — OneDrive وTo Do",
                "icon": "M",
                "category": "productivity",
                "category_label": "ملفات ومهام Microsoft",
                "short_description": "اربط OneDrive وTo Do والبريد والتقويم وجهات الاتصال وOneNote من خادم واحد.",
                "description": "تم اختيار sapientsai/microsoft365-mcp-server لأنه يجمع خدمات Microsoft Graph في خادم واحد ويدعم Streamable HTTP وOAuth proxy لكل مستخدم. يدعم فلتر personal وread-only بدل تجميع خوادم صغيرة منفصلة.",
                "url": "https://github.com/sapientsai/microsoft365-mcp-server",
                "license": "MIT",
                "trust_note": "يتطلب نشر خادمك الخاص على HTTPS وتسجيل تطبيق Microsoft Entra. ابدأ بـMS365_PRESETS=personal وMS365_READ_ONLY=true؛ لا تفعّل Teams أو الصلاحيات المؤسسية أو الكتابة قبل مراجعتها. رموز Microsoft تُحفظ مشفرة على الخادم وفق إعداداته، وكل استدعاء أداة يظل خاضعًا لموافقة VEIO.",
                "action_label": "تجهيز Microsoft 365",
                "action": lambda _checked=False: configure_mcp_template(
                    "microsoft365",
                    "Microsoft 365 OAuth",
                    "",
                    "",
                    "شغّل خادم sapientsai/microsoft365-mcp-server على جهاز أو خادم تملكه، مع HTTPS عام. اضبط في الخادم MS365_AUTH_MODE=oauth-proxy وTRANSPORT_TYPE=httpStream وPORT=8080 وMS365_TENANT_ID=common، ثم أنشئ تطبيق Microsoft Entra وأدخل MS365_CLIENT_ID وMS365_CLIENT_SECRET وMS365_OAUTH_BASE_URL في بيئة الخادم. ابدأ بـMS365_PRESETS=personal وMS365_READ_ONLY=true. بعد النشر أدخل عنوان MCP النهائي مثل https://your-host/mcp في خانة العنوان ثم أضف الخادم.",
                    "هذا الخادم قد يصل إلى البريد والملفات والتقويم والمهام. اترك MS365_READ_ONLY=true، ولا تستخدم MS365_ORG_MODE أو صلاحيات الكتابة في البداية. اجعل خادمك خلف HTTPS proxy، ولا تنشره على الإنترنت من دون TLS وضوابط الوصول. لا تضع أسرار Entra في VEIO؛ هي تخص الخادم الذي تستضيفه.",
                    oauth_enabled_value=True,
                    oauth_auth_method_value="none",
                ),
                "tags": ["microsoft365", "onedrive", "sharepoint", "todo", "outlook", "onedrive", "oauth", "mcp"],
                "enabled": True,
            },
            {
                "title": "Spotify — الموسيقى والتحكم بالتشغيل",
                "icon": "♫",
                "category": "media",
                "category_label": "موسيقى وترفيه",
                "short_description": "ابحث عن الموسيقى وتحكم في التشغيل وأنشئ قوائم وعدّل مكتبتك من LUNA.",
                "description": "اختير iceener/spotify-streamable-mcp-server لأنه يدعم Streamable HTTP وOAuth proxy مع PKCE وتخزين مشفر لرموز Spotify، ويقبل عملاء MCP ببروتوكول 2025 عبر legacy stateless mode.",
                "url": "https://github.com/iceener/spotify-streamable-mcp-server",
                "license": "MIT",
                "trust_note": "الخادم يحتاج نشرًا مستقلًا (Cloudflare Worker أو Bun) وحساب Spotify Developer. عند التفويض يطلب تسع نطاقات تشمل تعديل قوائم التشغيل والتحكم في الأجهزة وتعديل المكتبة، ولا يقدم إعدادًا للقراءة فقط. راجع الصلاحيات بعناية؛ كل أداة تظل خاضعة لموافقة VEIO.",
                "action_label": "تجهيز خادم Spotify",
                "action": lambda _checked=False: configure_mcp_template(
                    "spotify",
                    "Spotify OAuth",
                    "",
                    "",
                    "انشر مشروع iceener/spotify-streamable-mcp-server في Cloudflare Workers (مفضل لتخفيف الحمل على جهازك) أو شغّله مع Bun 1.4+ وNode.js 22.18+. أنشئ Spotify Developer App واضبط SPOTIFY_CLIENT_ID وSPOTIFY_CLIENT_SECRET وRS_TOKENS_ENC_KEY وMCP_PUBLIC_URL وAUTH_MODE=oauth وOAUTH_ISSUER_URL وOAUTH_AUTHORIZATION_URL وOAUTH_TOKEN_URL وOAUTH_REGISTRATION_URL. أضف Redirect URI https://your-host/oauth/callback في Spotify Developer Dashboard. اضبط MCP_LEGACY_MODE=stateless لقبول عملاء MCP إصدار 2025، ثم أدخل عنوان MCP المنشور الذي ينتهي بـ/mcp في VEIO واضغط إضافة الخادم.",
                    "التفويض يطلب جميع النطاقات التسعة من Spotify: قراءة وتعديل القوائم، التحكم في التشغيل، وقراءة وتعديل المكتبة. لا يوجد وضع read-only في مصدر المشروع. ابدأ بحساب تجريبي ولا تسمح لأي أداة إلا بعد مراجعة الإجراء.",
                    oauth_enabled_value=True,
                    oauth_auth_method_value="none",
                ),
                "tags": ["spotify", "music", "playback", "playlist", "library", "oauth", "pkce", "mcp"],
                "enabled": True,
            },
            {
                "title": "n8n — أتمتة وربط التطبيقات",
                "icon": "⛭",
                "category": "automation",
                "category_label": "أتمتة وسير عمل",
                "short_description": "دع LUNA تستكشف وتختبر وتدير Workflows التي تسمح بها داخل n8n.",
                "description": "نستخدم خادم MCP المدمج داخل n8n نفسه بدل تنزيل حزمة n8n-MCP الضخمة. يتصل VEIO مباشرة عبر Streamable HTTP على /mcp-server/http بمفتاح Instance-level MCP.",
                "url": "https://github.com/n8n-io/n8n",
                "license": "n8n Sustainable Use License (fair-code)",
                "trust_note": "يتطلب n8n 2.18.4+ وحساب Owner أو Admin لتفعيل Instance-level MCP. الخادم معطّل افتراضيًا، والـworkflows لا تصبح متاحة إلا بعد إظهارها صراحة. ابدأ بنسخة تجريبية وWorkflows مخصصة للاختبار، واحفظ التوكن في متغير بيئة.",
                "action_label": "تجهيز n8n",
                "action": lambda _checked=False: configure_mcp_template(
                    "n8n",
                    "n8n Instance MCP",
                    "http://127.0.0.1:5678/mcp-server/http",
                    "VEIO_N8N_MCP_TOKEN",
                    "في n8n افتح Settings ثم Instance-level MCP، واجعل MCP status = Enabled، ثم Connect your client واختر API key وانسخ Access token. أبقِ n8n محليًا على 127.0.0.1:5678 أو استخدم نطاق HTTPS موثوقًا. احفظ التوكن في متغير البيئة VEIO_N8N_MCP_TOKEN ثم اضغط إضافة الخادم. فعّل فقط Workflows الاختبارية التي تريد إتاحتها للمساعد.",
                    "توكن Instance-level MCP يمنح وصولًا إلى الـworkflows التي تعرضها. لا تضع التوكن في integrations.json ولا تعرض واجهة n8n للإنترنت من دون حماية. تغييرات الـworkflow دائمة وقد تؤثر على عمليات حقيقية؛ استخدم نسخة staging وراجع التغييرات قبل تشغيلها.",
                    key_header_value="Authorization",
                    key_prefix_value="Bearer ",
                ),
                "tags": ["n8n", "automation", "workflow", "integrations", "webhook", "mcp"],
                "enabled": True,
            }
        ]

        for index, item in enumerate(store_items):
            card = build_store_card(item)
            store_card_rows.append((card, item))
            store_grid.addWidget(card, index // 2, index % 2)

    def manage_installed_skills():
        tabs.setCurrentWidget(skills_page)

    def manage_installed_mcp():
        tabs.setCurrentWidget(mcp_page)

    def manage_installed_python():
        tabs.setCurrentWidget(plugins_page)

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
            preview_text.setPlainText(_tr(f"تم حفظ تقييمك المحلي للمهارة {name}: {rating}/5."))
        except Exception as exc:
            QMessageBox.critical(dialog, "تعذر حفظ التقييم", str(exc)[:800])

    def update_skill():
        name = selected_skill_name()
        item = installed_cache.get(name, {})
        if not name or not item.get("managed_by_veio") or not item.get("can_update", True):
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
        preview_text.setPlainText(_tr(f"جارٍ فحص آخر إصدار من {name}..."))
        def success(result):
            refresh_skills()
            update_skill_button.setEnabled(True)
            preview_text.setPlainText(
                f"{result.get('message', 'اكتمل التحديث.')}\n"
                f"المهارة: {result.get('name')} · الإصدار: {result.get('revision')}"
            )
        def failure(message):
            update_skill_button.setEnabled(True)
            preview_text.setPlainText(_tr("تعذر تحديث المهارة:\n" + message))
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
                oauth_enabled=oauth_enabled_checkbox.isChecked(),
                oauth_client_id_env=oauth_client_id_env.text(),
                oauth_client_secret_env=oauth_client_secret_env.text(),
                oauth_scope=oauth_scope.text(),
                oauth_auth_method=str(oauth_auth_method.currentData() or "none"),
            )
            refresh_mcp()
            QMessageBox.information(
                dialog, "تمت إضافة خادم MCP",
                f"تم حفظ {result['label']} في إعدادات VEIO.\n"
                "لم يتم الاتصال بالخادم بعد. استخدم مركز التكاملات لاختبار الاتصال مع موافقة الشبكة."
            )
        except Exception as exc:
            QMessageBox.critical(dialog, "تعذر إضافة الخادم", str(exc)[:1000])

    def connect_selected_mcp_oauth():
        item = mcp_servers.currentItem()
        if item is None:
            return
        name = item.data(Qt.UserRole)
        row = mcp_rows_cache.get(name, {})
        if not row.get("oauth_enabled"):
            return
        connect_mcp_oauth_button.setEnabled(False)
        def success(result):
            refresh_mcp()
            QMessageBox.information(
                dialog,
                "تم ربط خدمة MCP",
                f"تم تسجيل الدخول إلى {result.get('name')} بنجاح.\n"
                f"الأدوات التي أعلنها الخادم: {result.get('tool_count', 0)}. "
                "كل استخدام للأدوات يظل خاضعًا لموافقات VEIO."
            )
        def failure(message):
            refresh_mcp()
            QMessageBox.warning(
                dialog,
                "تعذر ربط خدمة OAuth",
                message + "\n\nراجع Client ID/Secret وRedirect URL وموافقة مسؤول مساحة العمل."
            )
        _run_async("connect_mcp_oauth", (name,), success, failure)

    def disconnect_selected_mcp_oauth():
        item = mcp_servers.currentItem()
        if item is None:
            return
        name = item.data(Qt.UserRole)
        answer = QMessageBox.question(
            dialog,
            "فصل جلسة OAuth",
            f"إزالة رموز الدخول المحفوظة لخادم {name} من مخزن VEIO المشفر؟",
            QMessageBox.Yes | QMessageBox.Cancel,
            QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        try:
            manager.disconnect_mcp_oauth(name)
            refresh_mcp()
            QMessageBox.information(dialog, "تم فصل الجلسة", "تمت إزالة جلسة OAuth المحفوظة من هذا الجهاز.")
        except Exception as exc:
            QMessageBox.critical(dialog, "تعذر فصل OAuth", str(exc)[:600])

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

    signed_import_plugin_button.clicked.connect(
        lambda: open_signed_plugin_import_dialog(dialog, plugin_runtime, refresh_plugins)
    )
    browse_plugin_button.clicked.connect(browse_plugin_directory)
    preview_plugin_button.clicked.connect(preview_plugin_package)
    install_plugin_button.clicked.connect(install_plugin_package)
    refresh_plugins_button.clicked.connect(refresh_plugins)
    remove_plugin_button.clicked.connect(remove_selected_plugin)
    run_plugin_button.clicked.connect(run_selected_plugin)
    installed_plugins_list.currentItemChanged.connect(lambda *_args: show_selected_plugin_source())
    preview_button.clicked.connect(preview_skill)
    browse_skill_zip_button.clicked.connect(browse_local_skill_zip)
    browse_skill_folder_button.clicked.connect(browse_local_skill_folder)
    browse_skill_manifest_button.clicked.connect(browse_local_skill_manifest)
    browse_claude_plugin_button.clicked.connect(browse_claude_plugin)
    browse_claude_plugin_folder_button.clicked.connect(browse_claude_plugin_folder)
    claude_plugin_github_button.clicked.connect(browse_claude_plugin_github)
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
    connect_mcp_oauth_button.clicked.connect(connect_selected_mcp_oauth)
    disconnect_mcp_oauth_button.clicked.connect(disconnect_selected_mcp_oauth)
    mcp_servers.itemSelectionChanged.connect(refresh_mcp_actions)
    refresh_skills()
    refresh_mcp()
    refresh_plugins()

    skills_installed_group[4].clicked.connect(manage_installed_skills)
    mcp_installed_group[4].clicked.connect(manage_installed_mcp)
    python_installed_group[4].clicked.connect(manage_installed_python)
    native_integrations_group[4].clicked.connect(refresh_installed_overview)
    add_menu = QMenu(add_menu_button)
    add_menu.addAction("إضافة مهارة من رابط GitHub", open_skill_install)
    add_menu.addAction("اكتشاف مهارات GitHub", open_skill_discovery)
    add_menu.addAction("استكشاف مهارات Slack الرسمية", open_slack_skills_discovery)
    add_menu.addAction("اكتشاف خوادم MCP من GitHub", open_mcp_discovery)
    add_menu.addAction("إدارة خادم MCP", open_mcp_management)
    add_menu.addAction("استيراد إضافة Python موقّعة", open_python_import)
    add_menu_button.clicked.connect(
        lambda: add_menu.exec(add_menu_button.mapToGlobal(add_menu_button.rect().bottomLeft()))
    )
    search_mcp_catalog_button.clicked.connect(search_mcp_catalog)
    mcp_repository_list.itemSelectionChanged.connect(
        lambda: (
            open_mcp_repository_button.setEnabled(mcp_repository_list.currentItem() is not None),
            prepare_mcp_repository_button.setEnabled(mcp_repository_list.currentItem() is not None),
        )
    )
    open_mcp_repository_button.clicked.connect(open_selected_mcp_repository)
    prepare_mcp_repository_button.clicked.connect(prepare_selected_mcp_repository)
    mcp_repository_list.itemDoubleClicked.connect(lambda *_args: open_selected_mcp_repository())
    store_search.textChanged.connect(lambda *_args: refresh_store_cards())
    store_category.currentIndexChanged.connect(lambda *_args: refresh_store_cards())
    tabs.currentChanged.connect(
        lambda _index: refresh_installed_overview()
        if tabs.currentWidget() is installed_page else None
    )
    initialize_store()
    refresh_store_cards()
    refresh_installed_overview()

    if not embedded:
        close_button = QPushButton("إغلاق")
        close_button.clicked.connect(dialog.accept)
        outer.addWidget(close_button)
        dialog.exec()
    return dialog
