# -*- coding: utf-8 -*-
"""نافذة معاينة النواتج المعزولة — المرحلة 9 (عرض بلا تنفيذ).

المتجر (veio_artifact_workspace) يخزّن HTML/SVG كمصدر خام فقط ولا يعرض شيئًا؛
هذه الوحدة هي طبقة العرض الوحيدة المسموحة، وعزلها ثلاثي الطبقات:
1) HTML يُدمج داخل <iframe sandbox> بلا أي صلاحية (بلا سكربتات/نماذج/نوافذ/تنقّل)
   — حجب على مستوى المتصفح حتى لو كانت إعدادات الصفحة متساهلة.
2) إعدادات QWebEngine نفسها: JavaScript مُعطّل، بلا وصول محلي أو شبكي، بلا
   إضافات، ومع اعتراض طلبات يحجب كل مخطط غير data/about إطلاقًا.
3) SVG يُعرض كصورة data:image/svg+xml (سياق صورة لا سياق مستند، فلا تُنفّذ
   سكربتاته ولا تُحمّل مراجعه الخارجية)، والأنواع النصية تُعرض بعد html.escape.

بلا QtWebEngine تبقى المعاينة عرضًا نصيًا خامًا غير مُفسَّر داخل QPlainTextEdit —
لا يوجد مسار تنفيذ في أي حالة. النافذة تقرأ من المتجر فقط ولا تعدل ولا تحفظ.
"""
from __future__ import annotations

from modules.ui.i18n import active_language, translate_text

import base64
import html as _html

MAX_PREVIEW_BYTES = 2 * 1024 * 1024  # نفس حد المتجر (MAX_CONTENT_BYTES)
_ALLOWED_KINDS = ("html", "svg", "markdown", "text", "code", "json", "csv")

try:
    from PySide6.QtCore import Qt, QThread, QUrl
    from PySide6.QtGui import QFont
    from PySide6.QtWidgets import (QApplication, QComboBox, QDialog,
                                   QHBoxLayout, QLabel, QListWidget,
                                   QListWidgetItem, QPlainTextEdit,
                                   QPushButton, QTabWidget, QVBoxLayout,
                                   QWidget)
    QT_AVAILABLE = True
except ImportError:  # بيئات بلا مكتبات Qt (اختبارات headless) — الدوال النقية تبقى صالحة
    QT_AVAILABLE = False

WEBENGINE_AVAILABLE = False
if QT_AVAILABLE:
    try:
        from PySide6.QtWebEngineCore import (QWebEngineSettings,
                                             QWebEngineUrlRequestInterceptor)
        from PySide6.QtWebEngineWidgets import QWebEngineView
        WEBENGINE_AVAILABLE = True
    except ImportError:
        WEBENGINE_AVAILABLE = False


def build_isolated_html(kind: str, content: str) -> str:
    """يبني مستند عرض معزولًا لمحتوى ناتج — يرفض ما لا يمكن عزله."""
    kind = str(kind or '').strip().lower()
    if kind not in _ALLOWED_KINDS:
        raise ValueError(f'unsupported preview kind: {kind}')
    if not isinstance(content, str):
        raise ValueError('preview content must be text')
    if len(content.encode('utf-8')) > MAX_PREVIEW_BYTES:
        raise ValueError('preview content exceeds the 2 MiB limit')
    if '\x00' in content:
        raise ValueError('binary content is not previewed')
    if kind == 'svg':
        encoded = base64.b64encode(content.encode('utf-8')).decode('ascii')
        return ('<!doctype html><html><head><meta charset="utf-8">'
                '<style>html,body{margin:0;padding:12px;background:#ffffff}</style>'
                '</head><body>'
                '<img alt="SVG preview (image context, scripts inert)" '
                f'src="data:image/svg+xml;base64,{encoded}">'
                '</body></html>')
    if kind == 'html':
        srcdoc = (content.replace('&', '&amp;').replace('"', '&quot;')
                  .replace('<', '&lt;').replace('>', '&gt;'))
        return ('<!doctype html><html><head><meta charset="utf-8">'
                '<style>html,body{margin:0;height:100%}'
                'iframe{border:0;width:100%;height:100%;background:#ffffff}'
                '</style></head><body>'
                '<iframe sandbox="" referrerpolicy="no-referrer" '
                f'title="isolated artifact preview" srcdoc="{srcdoc}">'
                '</iframe></body></html>')
    escaped = _html.escape(content)
    style = ('white-space:pre-wrap;word-break:break-word;'
             'font-family:Consolas,monospace;font-size:13px;'
             'margin:0;padding:12px;color:#111111;background:#ffffff;')
    return ('<!doctype html><html><head><meta charset="utf-8"></head><body>'
            f'<pre style="{style}">{escaped}</pre></body></html>')


def describe_preview_isolation() -> str:
    """وصف قصير لسياسة العزل الحالية — يُستخدم في النافذة والتقارير."""
    if WEBENGINE_AVAILABLE:
        return ('عرض معزول: HTML داخل iframe sandbox بلا سكربتات، JavaScript معطل، '
                'بلا وصول محلي أو شبكي، وكل طلب خارجي محجوب؛ SVG كصورة؛ والنصوص مخروفة.')
    return 'عرض نصي خام غير مُفسَّر (QtWebEngine غير متاح) — لا يوجد أي تنفيذ.'


if QT_AVAILABLE:

    _HARDENED_ATTRIBUTES = {
        'JavascriptEnabled': False,
        'LocalContentCanAccessFileUrls': False,
        'LocalContentCanAccessRemoteUrls': False,
        'PluginsEnabled': False,
        'ErrorPageEnabled': False,
        'HyperlinkAuditingEnabled': False,
        'FullScreenSupportEnabled': False,
        'PrintElementBackgroundsEnabled': False,
    }

    if WEBENGINE_AVAILABLE:

        class _BlockExternalRequests(QWebEngineUrlRequestInterceptor):
            """يحجب كل طلب غير data/about — منع التنقل وتحميل الموارد الخارجية."""

            def interceptRequest(self, info):
                try:
                    scheme = (info.requestUrl().scheme() or '').strip().lower()
                except Exception:
                    info.block(True)
                    return
                if scheme not in ('data', 'about'):
                    info.block(True)

    class ArtifactPreviewDialog(QDialog):
        """قارئ نواتج معزول: قائمة النواتج + إصداراته + مقارنة إصدارات."""

        def __init__(self, artifact_store, artifact_id=None, version=None, parent=None):
            super().__init__(parent)
            self.store = artifact_store
            self.setWindowTitle('VEIO — معاينة النواتج المعزولة')
            self.setObjectName('artifactPreviewDialog')
            self.resize(980, 640)

            root = QHBoxLayout(self)
            self.list = QListWidget(self)
            self.list.setObjectName('artifactPreviewList')
            self.list.setFixedWidth(280)
            self.list.itemSelectionChanged.connect(self._on_artifact_selected)
            root.addWidget(self.list)

            side = QVBoxLayout()
            side.setContentsMargins(12, 12, 12, 12)
            root.addLayout(side, 1)

            self.status_label = QLabel(describe_preview_isolation(), self)
            self.status_label.setObjectName('artifactPreviewStatus')
            self.status_label.setWordWrap(True)
            side.addWidget(self.status_label)

            row = QHBoxLayout()
            row.addWidget(QLabel('الإصدار:', self))
            self.version_combo = QComboBox(self)
            self.preview_button = QPushButton('معاينة معزولة للإصدار المحدد', self)
            self.preview_button.clicked.connect(self._show_preview)
            self.reload_button = QPushButton('تحديث القوائم', self)
            self.reload_button.clicked.connect(self.refresh)
            row.addWidget(self.version_combo, 1)
            row.addWidget(self.preview_button)
            row.addWidget(self.reload_button)
            side.addLayout(row)

            self.tabs = QTabWidget(self)
            preview_host = QWidget(self)
            preview_layout = QVBoxLayout(preview_host)
            preview_layout.setContentsMargins(0, 0, 0, 0)
            if WEBENGINE_AVAILABLE:
                self.view = QWebEngineView(preview_host)
                self._harden_view(self.view)
                preview_layout.addWidget(self.view)
                self.fallback_view = None
            else:
                self.view = None
                self.fallback_view = QPlainTextEdit(preview_host)
                self.fallback_view.setReadOnly(True)
                preview_layout.addWidget(self.fallback_view)
            self.tabs.addTab(preview_host, 'معاينة معزولة')

            diff_host = QWidget(self)
            diff_layout = QVBoxLayout(diff_host)
            diff_row = QHBoxLayout()
            diff_row.addWidget(QLabel('من:', diff_host))
            self.diff_from = QComboBox(diff_host)
            diff_row.addWidget(self.diff_from)
            diff_row.addWidget(QLabel('إلى:', diff_host))
            self.diff_to = QComboBox(diff_host)
            diff_row.addWidget(self.diff_to)
            self.diff_button = QPushButton('مقارنة الإصدارين', diff_host)
            self.diff_button.clicked.connect(self._show_diff)
            diff_row.addWidget(self.diff_button)
            diff_row.addStretch(1)
            diff_layout.addLayout(diff_row)
            self.diff_view = QPlainTextEdit(diff_host)
            self.diff_view.setReadOnly(True)
            self.diff_view.setFont(QFont('Consolas', 10))
            diff_layout.addWidget(self.diff_view, 1)
            self.tabs.addTab(diff_host, 'مقارنة إصدارات')
            side.addWidget(self.tabs, 1)

            self.refresh()
            if artifact_id:
                self._select_artifact(artifact_id)
                if version:
                    index = self.version_combo.findData(int(version))
                    if index >= 0:
                        self.version_combo.setCurrentIndex(index)

        # ---------- التصلّب ----------

        @staticmethod
        def _harden_view(view):
            settings = view.settings()
            for name, value in _HARDENED_ATTRIBUTES.items():
                attribute = getattr(QWebEngineSettings.WebAttribute, name, None)
                if attribute is not None:
                    settings.setAttribute(attribute, value)
            view.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
            interceptor = _BlockExternalRequests(view)
            try:
                view.page().profile().setUrlRequestInterceptor(interceptor)
            except Exception:
                pass

        # ---------- القوائم ----------

        def refresh(self):
            self.list.blockSignals(True)
            self.list.clear()
            try:
                rows = self.store.list_artifacts(include_archived=False)
            except Exception as exc:
                rows = []
                self.status_label.setText(translate_text(f'تعذر تحديث قائمة النواتج: {exc}', active_language()))
            for row in rows[:100]:
                title = str(row.get('title', '') or '(بدون عنوان)')
                item = QListWidgetItem(f"{title} — v{row.get('current_version', '?')}", self.list)
                item.setData(Qt.ItemDataRole.UserRole, row.get('id'))
                self.list.addItem(item)
            self.list.blockSignals(False)
            if self.list.currentRow() < 0 and self.list.count():
                self.list.setCurrentRow(0)

        def _select_artifact(self, artifact_id):
            for index in range(self.list.count()):
                if self.list.item(index).data(Qt.ItemDataRole.UserRole) == artifact_id:
                    self.list.setCurrentRow(index)
                    return
            self.refresh()
            for index in range(self.list.count()):
                if self.list.item(index).data(Qt.ItemDataRole.UserRole) == artifact_id:
                    self.list.setCurrentRow(index)
                    return

        def _on_artifact_selected(self):
            self._refresh_versions()
            self._show_preview()

        def _selected_artifact_id(self):
            item = self.list.currentItem()
            return item.data(Qt.ItemDataRole.UserRole) if item else None

        def _refresh_versions(self):
            self.version_combo.blockSignals(True)
            self.diff_from.blockSignals(True)
            self.diff_to.blockSignals(True)
            self.version_combo.clear()
            self.diff_from.clear()
            self.diff_to.clear()
            artifact_id = self._selected_artifact_id()
            if artifact_id:
                try:
                    rows = self.store.list_versions(artifact_id)
                except Exception:
                    rows = []
                for row in rows:
                    label = f"v{row.get('version')} — {row.get('created_at', '')} {row.get('note', '')}".strip()
                    self.version_combo.addItem(label, row.get('version'))
                    self.diff_from.addItem(label, row.get('version'))
                    self.diff_to.addItem(label, row.get('version'))
                if self.diff_to.count() > 1:
                    self.diff_to.setCurrentIndex(self.diff_to.count() - 1)
                    self.diff_from.setCurrentIndex(self.diff_to.count() - 2)
            self.version_combo.blockSignals(False)
            self.diff_from.blockSignals(False)
            self.diff_to.blockSignals(False)

        # ---------- العرض ----------

        def _show_preview(self):
            artifact_id = self._selected_artifact_id()
            if not artifact_id:
                return
            version = self.version_combo.currentData()
            try:
                record = self.store.get_artifact(
                    artifact_id,
                    version=int(version) if version else None,
                    include_content=True,
                )
                document = build_isolated_html(
                    str(record.get('kind', '')), str(record.get('content', '') or ''))
            except Exception as exc:
                self.status_label.setText(translate_text(f'تعذر تجهيز المعاينة المعزولة: {exc}', active_language()))
                return
            self.status_label.setText(translate_text(describe_preview_isolation(), active_language()))
            if self.view is not None:
                self.view.setHtml(document, QUrl('about:blank'))
            else:
                self.fallback_view.setPlainText(str(record.get('content', '') or ''))

        def _show_diff(self):
            artifact_id = self._selected_artifact_id()
            from_version = self.diff_from.currentData()
            to_version = self.diff_to.currentData()
            if not artifact_id or from_version is None or to_version is None:
                self.diff_view.setPlainText(translate_text('اختر ناتجًا له إصداران على الأقل للمقارنة.', active_language()))
                return
            try:
                result = self.store.diff_versions(artifact_id, int(from_version), int(to_version))
                self.diff_view.setPlainText(result.get('diff', ''))
            except Exception as exc:
                self.diff_view.setPlainText(translate_text(f'تعذر المقارنة: {exc}', active_language()))

    # حيازة مرجعية تمنع حذف النافذة المفتوحة من الذاكرة قبل إغلاقها.
    _OPEN_DIALOGS: list = []

    def open_artifact_preview(artifact_store, artifact_id=None, *, version=None, parent=None):
        """يفتح نافذة المعاينة المعزولة من أداة الوكيل — بلا تنفيذ وبلا حجب لمسار الدردشة."""
        app = QApplication.instance()
        if app is None:
            return ('المعاينة المعزولة غير متاحة الآن: واجهة Qt غير مهيأة. '
                    'استخدم get_workspace_artifact أو diff_workspace_artifact_versions بدلًا منها.')
        if QThread.currentThread() is not app.thread():
            return 'المعاينة المعزولة تُفتح من خيط الواجهة فقط؛ أعد المحاولة من الدردشة الرئيسية.'
        if artifact_store is None:
            return 'لا يوجد مخزن نواتج مهيأ.'
        if artifact_id:
            try:
                artifact_store.get_artifact(
                    artifact_id,
                    version=int(version) if version else None,
                    include_content=False,
                )
            except Exception as exc:
                return f'تعذر العثور على الناتج المطلوب للمعاينة: {exc}'
        dialog = ArtifactPreviewDialog(
            artifact_store, artifact_id=artifact_id, version=version, parent=parent)
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()
        _OPEN_DIALOGS.append(dialog)
        while len(_OPEN_DIALOGS) > 5:
            old = _OPEN_DIALOGS.pop(0)
            try:
                old.close()
            except Exception:
                pass
        return f'تم فتح نافذة المعاينة المعزولة. ({describe_preview_isolation()})'


__all__ = ['MAX_PREVIEW_BYTES', 'build_isolated_html', 'describe_preview_isolation',
           'open_artifact_preview']
