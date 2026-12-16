# -*- coding: utf-8 -*-
"""مركز التكاملات وتأكيد تنفيذ الإضافات — منتقاة حرفيًا من main.py (المرحلة 3، دفعة 24).

عقد ربط صارم بنمط services/commands وservices/agent_tools: `bind(**services)`
يقبل 13 أسماء لا غير (فتبقى أجسام الدوال حرفية بلا أي تعديل) ويرفض
الناقص والزائد. كل الأسماء المربوطة تُقرأ وقت تنفيذ الدوال لا وقت التثبيت،
والربط في main قبل `app.exec()` — مكافئ لنطاق main السابق.
"""
from __future__ import annotations

import threading

from luna_integrations import IntegrationError
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QDialog, QHBoxLayout, QMessageBox,
                               QPushButton, QScrollArea, QVBoxLayout, QWidget)

REQUIRED = (
    'APP_FOUNDATION',
    'INTEGRATIONS',
    'LOK',
    '_EXECUTION_GATE',
    '_grant_agent_permission',
    '_integration_bridge',
    '_luna_allow_cloud',
    '_plain_build_card',
    '_plain_label',
    '_repolish',
    'open_settings_section',
    'settings_manage_integrations_page',
    'window',
)
_bound: dict = {}

APP_FOUNDATION = None
INTEGRATIONS = None
LOK = None
_EXECUTION_GATE = None
_grant_agent_permission = None
_integration_bridge = None
_luna_allow_cloud = None
_plain_build_card = None
_plain_label = None
_repolish = None
open_settings_section = None
settings_manage_integrations_page = None
window = None

def bind(**services) -> None:
    """يربط خدمات الوحدة بالأسماء الأصلية — يرفض الناقص والزائد (fail-closed)."""
    missing = [name for name in REQUIRED if name not in services]
    extra = [name for name in services if name not in REQUIRED]
    if missing or extra:
        raise TypeError(f'integrations_center bind: missing={missing} extra={extra}')
    for name, value in services.items():
        globals()[name] = value
    _bound.update(services)


def bound() -> dict:
    """أسماء الخدمات المربوطة فعليًا (للحراسة والاختبارات)."""
    return dict(_bound)


def open_integrations_center(embedded=False):
    if not embedded and 'settings_manage_integrations_page' in globals():
        open_settings_section('integrations')
        return settings_manage_integrations_page
    dialog = QWidget(window) if embedded else QDialog(window)
    dialog.setObjectName('integrationsCenter')
    dialog.setWindowTitle('التكاملات وحالة الأنظمة')
    dialog.resize(760, 760)
    dialog.setLayoutDirection(Qt.RightToLeft)
    outer = QVBoxLayout(dialog)
    intro = _plain_label(
        'حالة فعلية لتكاملات VEIO ومشروعات المقارنة. «مكيّف» يعني أن VEIO تستخدم تنفيذها الخاص، '
        'وليس تشغيل إطار المصدر الأصلي. المراجع المحفوظة لا تُحسب كميزات فعالة.',
        'workspaceCardHint', wrap=True
    )
    outer.addWidget(intro)
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    content = QWidget()
    cards_layout = QVBoxLayout(content)
    cards_layout.setContentsMargins(8, 8, 8, 8)
    scroll.setWidget(content)
    outer.addWidget(scroll, 1)

    state_labels = {
        'ready': 'جاهز',
        'running': 'يعمل الآن',
        'configured': 'مُعدّ — يحتاج تشغيلًا',
        'stopped': 'متوقف',
        'not_managed': 'غير مُدار حاليًا',
        'adapted': 'مكيّف داخل VEIO',
        'partial': 'تنفيذ جزئي',
        'needs_setup': 'يحتاج إعدادًا',
        'missing_key': 'يحتاج مفتاحًا',
        'unsupported': 'غير مدعوم',
        'misconfigured': 'إعداد غير صالح',
    }
    rows = {}
    for item in INTEGRATIONS.status():
        card, layout = _plain_build_card(cards_layout, item['label'], item['detail'])
        is_local_record = item['kind'] in {'local', 'capability'}
        pill = _plain_label(
            state_labels.get(item['state'], item['state']),
            'statusOk' if item['state'] in {'ready', 'running', 'adapted'} else 'workspaceCardHint'
        )
        result = _plain_label('', 'integrationsResult', wrap=True)
        test_button = QPushButton('اختبار الاتصال')
        test_button.setObjectName('integrationTestButton')
        test_button.setCursor(Qt.PointingHandCursor)
        # السجلات المحلية (local/capability) بلا زر اختبار خارجي أصلًا؛
        # الباقي: جاهز + سماح سحابي صريح فقط — حارس الخصوصية المركزي.
        if not (item['kind'] in {'local', 'capability'}):
            test_button.setEnabled(item['state'] == 'ready' and _luna_allow_cloud())
        else:
            test_button.setEnabled(False)
        if is_local_record:
            result.setText('سجل تشخيص محلي؛ لا ينفذ اتصالًا عند فتح هذه اللوحة.')
        elif not _luna_allow_cloud():
            result.setText('موقوف في وضع الخصوصية الخاص — لا يتم اختبار أي اتصال خارجي.')
        top = QHBoxLayout()
        top.addWidget(pill)
        top.addStretch()
        top.addWidget(test_button)
        layout.addLayout(top)
        layout.addWidget(result)
        rows[item['name']] = (test_button, result)

        def run_test(_checked=False, name=item['name'], kind=item['kind']):
            button, label_widget = rows[name]
            button.setEnabled(False)
            label_widget.setText('جارٍ الاختبار...')

            def worker():
                try:
                    if not _luna_allow_cloud():
                        raise IntegrationError("وضع الخصوصية الخاص يمنع اختبار اتصالات GitHub وGoogle Calendar وMCP.")
                    if kind == "mcp" and not _grant_agent_permission(
                        "network", f"MCP server {name}: tools/list"
                    ):
                        raise IntegrationError("لم تُمنح موافقة الشبكة لاختبار خادم MCP.")
                    if kind == "a2a" and not _grant_agent_permission(
                        "network", f"A2A agent {name}: agent-card:get"
                    ):
                        raise IntegrationError("لم تُمنح موافقة الشبكة لاختبار وكيل A2A.")
                    if name == "google_calendar" and not _grant_agent_permission(
                        "network", "Google Calendar: events.list:primary"
                    ):
                        raise IntegrationError("لم تُمنح موافقة الشبكة لاختبار Google Calendar.")
                    _integration_bridge.finished.emit(name, True, INTEGRATIONS.test(name))
                except IntegrationError as exc:
                    _integration_bridge.finished.emit(name, False, str(exc))
                except Exception as exc:
                    _integration_bridge.finished.emit(name, False, 'خطأ غير متوقع: ' + type(exc).__name__)
            threading.Thread(target=worker, daemon=True).start()
        test_button.clicked.connect(run_test)

    # اكتشاف الإضافات المحلية (نظام #25): مسح محلي بلا شبكة — معاينة فقط قبل أي تثبيت.
    from modules.ui.local_plugin_discovery import build_local_plugin_discovery_section
    cards_layout.addWidget(build_local_plugin_discovery_section(content))

    def show_result(name, ok, text):
        if name in rows:
            try:
                button, label_widget = rows[name]
                label_widget.setObjectName('statusOk' if ok else 'statusError'); _repolish(label_widget)
                label_widget.setText(text); button.setEnabled(True)
            except RuntimeError:  # أُغلقت النافذة قبل وصول النتيجة
                pass
    _integration_bridge.finished.connect(show_result)
    if embedded:
        dialog.destroyed.connect(lambda *_args: _integration_bridge.finished.disconnect(show_result))
    else:
        dialog.finished.connect(lambda _code: _integration_bridge.finished.disconnect(show_result))
        close_button = QPushButton('إغلاق'); close_button.clicked.connect(dialog.accept)
        outer.addWidget(close_button)
    outer.addStretch()
    if not embedded:
        dialog.exec()
    return dialog


def _confirm_plugin_execution(request, parent=None):
    """Ask once, then return a closure that consumes the exact central approval in the worker."""
    if (
        APP_FOUNDATION is None or _EXECUTION_GATE is None
        or LOK.emergency_stopped or request is None
        or not getattr(request, 'permission_description', '')
    ):
        return None

    description = request.permission_description
    prompt = (
        f"تشغيل إضافة Python: {request.name} ({request.plugin_id}) الإصدار {request.version}\n\n"
        "الكود سيعمل داخل WebAssembly بمهلة 5 ثوانٍ وحد ذاكرة 128 MiB. "
        "لن يحصل على ملفات الجهاز أو الشبكة أو مفاتيح VEIO أو أدوات MCP.\n\n"
        f"بصمة الكود SHA-256:\n{request.source_sha256}\n\n"
        f"بصمة المدخلات SHA-256:\n{request.input_sha256}\n\n"
        "الموافقة لمرة واحدة لهذا الكود والمدخلات فقط. أي تعديل يتطلب موافقة جديدة."
    )
    answer = QMessageBox.warning(
        parent or QApplication.activeWindow(),
        "موافقة تشغيل إضافة غير موثوقة",
        prompt,
        QMessageBox.Yes | QMessageBox.Cancel,
        QMessageBox.Cancel,
    )
    if answer != QMessageBox.Yes:
        return None
    if not _grant_agent_permission('plugin_execute', description):
        return None

    def consume_exact_approval(actual_request):
        if (
            actual_request != request
            or APP_FOUNDATION is None
            or _EXECUTION_GATE is None
            or LOK.emergency_stopped
        ):
            return False
        try:
            _EXECUTION_GATE.require('plugin_execute', description, origin='user')
            return True
        except Exception:
            return False

    return consume_exact_approval
