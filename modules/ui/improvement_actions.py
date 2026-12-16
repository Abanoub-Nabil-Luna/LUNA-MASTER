# -*- coding: utf-8 -*-
"""أفعال التحسين والمسح الضوئي للمشروع — منتقاة حرفيًا من main.py (المرحلة 3، دفعة 25).

عقد ربط صارم بنمط الدفعات السابقة: `bind(**services)` يقبل
10 أسماء لا غير (فتبقى أجسام الدوال حرفية بلا أي تعديل) ويرفض
الناقص والزائد. كل الأسماء المربوطة تُقرأ وقت تنفيذ الدوال لا وقت التثبيت،
والربط في main قبل `app.exec()` — مكافئ لنطاق main السابق.
"""
from __future__ import annotations

from modules.ui.i18n import active_language, translate_block


REQUIRED = (
    'add_chat_message',
    'cleanup_improvement_worker',
    'create_improvement_engine',
    'improvement_workers',
    'on_improvement_error',
    'refresh_suggestions',
    'scan_button',
    'set_improvement_buttons_enabled',
    'suggestions_container',
    'update_improvement_status',
)
_bound: dict = {}


def _tr(value):
    return translate_block(value, active_language())

add_chat_message = None
cleanup_improvement_worker = None
create_improvement_engine = None
improvement_workers = None
on_improvement_error = None
refresh_suggestions = None
scan_button = None
set_improvement_buttons_enabled = None
suggestions_container = None
update_improvement_status = None

def bind(**services) -> None:
    """يربط خدمات الوحدة بالأسماء الأصلية — يرفض الناقص والزائد (fail-closed)."""
    missing = [name for name in REQUIRED if name not in services]
    extra = [name for name in services if name not in REQUIRED]
    if missing or extra:
        raise TypeError(f'improvement_actions bind: missing={missing} extra={extra}')
    for name, value in services.items():
        globals()[name] = value
    _bound.update(services)


def bound() -> dict:
    """أسماء الخدمات المربوطة فعليًا (للحراسة والاختبارات)."""
    return dict(_bound)


def finish_accept_all(results):
    suggestions_container.setEnabled(True)
    set_improvement_buttons_enabled(True)
    summary = (
        "انتهت عملية قبول الكل.\n"
        f"إجمالي الاقتراحات المعلّقة: {results.get('total', 0)}\n"
        f"تم تطبيقها بنجاح: {results.get('succeeded', 0)}\n"
        f"فشلت: {results.get('failed', 0)}"
    )
    update_improvement_status(_tr(
        f"اكتملت العملية: نجاح {results.get('succeeded', 0)}، فشل {results.get('failed', 0)}."
    ))
    add_chat_message(_tr('قبول كل الاقتراحات'), _tr(summary), '#7ee787')
    for detail in results.get('details', []):
        if not detail.get('ok'):
            add_chat_message(
                _tr('تعذر تطبيق اقتراح: ' + str(detail.get('title', 'غير معروف'))),
                _tr(str(detail.get('message', 'سبب غير محدد'))), '#ff7777'
            )
    refresh_suggestions()


def on_project_scan_completed(report):
    summary = report.get('summary', {})
    msg = (f"انتهى فحص المشروع.\nإجمالي الملفات: {summary.get('total_files',0)}\n"
           f"ملفات Python: {summary.get('python_files',0)}\nالسليمة: {summary.get('valid_python_files',0)}\n"
           f"ذات أخطاء صياغة: {summary.get('invalid_python_files',0)}\nالمشكلات: {summary.get('total_issues',0)}\n"
           f"الاقتراحات: {report.get('suggestions_count',0)}")
    update_improvement_status(_tr('اكتمل الفحص.')); add_chat_message(_tr('التطوير الذاتي'), _tr(msg), '#7ee787'); refresh_suggestions()


def start_project_scan():
    if not scan_button.isEnabled(): return
    set_improvement_buttons_enabled(False); update_improvement_status(_tr('جاري فحص ملفات المشروع...'))
    try:
        engine = create_improvement_engine(); improvement_workers.append(engine)
        engine.status_changed.connect(lambda status: update_improvement_status(_tr(status)))
        engine.scan_completed.connect(on_project_scan_completed)
        engine.error_occurred.connect(on_improvement_error)
        engine.finished.connect(lambda e=engine: cleanup_improvement_worker(e))
        engine.start()
    except Exception as e:
        set_improvement_buttons_enabled(True); on_improvement_error(str(e))


def create_project_sandbox():
    try:
        update_improvement_status(_tr('جاري إنشاء نسخة اختبار منفصلة...'))
        destination = create_improvement_engine().create_sandbox()
        add_chat_message(_tr('مختبر الاختبار'), _tr(f'تم إنشاء نسخة اختبار منفصلة.\nالمسار: {destination}\nالملفات الأصلية لم يتم تعديلها.'), '#7ee787')
        update_improvement_status(_tr('تم إنشاء مختبر الاختبار.'))
    except Exception as e:
        on_improvement_error(str(e))
