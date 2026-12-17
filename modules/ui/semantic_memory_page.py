# -*- coding: utf-8 -*-
"""تحديث صفحة الذاكرة الدلالية — منتقاة حرفيًا من main.py (المرحلة 3، دفعة 24).

عقد ربط صارم بنمط services/commands وservices/agent_tools: `bind(**services)`
يقبل 7 أسماء لا غير (فتبقى أجسام الدوال حرفية بلا أي تعديل) ويرفض
الناقص والزائد. كل الأسماء المربوطة تُقرأ وقت تنفيذ الدوال لا وقت التثبيت،
والربط في main قبل `app.exec()` — مكافئ لنطاق main السابق.
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QListWidgetItem

REQUIRED = (
    'MEMORY_PLUS',
    'semantic_memory_delete_button',
    'semantic_memory_export_button',
    'semantic_memory_feedback',
    'semantic_memory_list',
    'semantic_memory_note',
    'semantic_memory_search',
)
_bound: dict = {}

MEMORY_PLUS = None
semantic_memory_delete_button = None
semantic_memory_export_button = None
semantic_memory_feedback = None
semantic_memory_list = None
semantic_memory_note = None
semantic_memory_search = None

def bind(**services) -> None:
    """يربط خدمات الوحدة بالأسماء الأصلية — يرفض الناقص والزائد (fail-closed)."""
    missing = [name for name in REQUIRED if name not in services]
    extra = [name for name in services if name not in REQUIRED]
    if missing or extra:
        raise TypeError(f'semantic_memory_page bind: missing={missing} extra={extra}')
    for name, value in services.items():
        globals()[name] = value
    _bound.update(services)


def bound() -> dict:
    """أسماء الخدمات المربوطة فعليًا (للحراسة والاختبارات)."""
    return dict(_bound)


def refresh_semantic_memory_page(*_args):
    # The page wires its signals before main binds this module's UI services.
    # Ignore that construction-time callback; main performs the first real refresh
    # immediately after _bind_semantic_memory_page_services completes.
    if any(globals()[name] is None for name in REQUIRED if name != 'MEMORY_PLUS'):
        return
    semantic_memory_list.clear()
    if MEMORY_PLUS is None:
        semantic_memory_note.setText('محرك الذاكرة الدلالية غير متاح في هذه الجلسة.')
        semantic_memory_delete_button.setEnabled(False)
        semantic_memory_export_button.setEnabled(False)
        semantic_memory_feedback.setText('لا توجد بيانات يمكن عرضها.')
        return
    query = semantic_memory_search.text().strip()
    list_fn = getattr(MEMORY_PLUS, 'list_items', None)
    search_fn = getattr(MEMORY_PLUS, 'search', None)
    can_delete = callable(getattr(MEMORY_PLUS, 'delete_item', None))
    can_export = callable(getattr(MEMORY_PLUS, 'export_items', None))
    try:
        if callable(list_fn):
            records = list_fn(query=query, limit=200)
            semantic_memory_note.setText('المخزن المحلي: الحذف الدقيق والتصدير متاحان.')
        elif query and callable(search_fn):
            records = search_fn(query, k=100)
            semantic_memory_note.setText('المحرك الخارجي يدعم البحث، لكن لا يوفّر سردًا شاملًا أو حذفًا دقيقًا من هذه الواجهة.')
        else:
            records = []
            semantic_memory_note.setText('المحرك الحالي لا يوفّر عرضًا شاملًا. اكتب عبارة بحث لاسترجاع النتائج المتاحة.')
        for record in records or []:
            if not isinstance(record, dict):
                continue
            text_value = str(record.get('text') or record.get('memory') or '').strip()
            if not text_value:
                continue
            kind = str(record.get('kind') or (record.get('meta') or {}).get('kind') or 'معلومة')
            updated = str(record.get('updated') or record.get('created') or record.get('created_at') or '')
            label = text_value + (f"\\nالنوع: {kind} · {updated[:19]}" if updated else f"\\nالنوع: {kind}")
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, str(record.get('id') or record.get('memory_id') or ''))
            item.setData(Qt.UserRole + 1, text_value)
            semantic_memory_list.addItem(item)
        semantic_memory_delete_button.setEnabled(can_delete)
        semantic_memory_export_button.setEnabled(can_export)
        semantic_memory_feedback.setText(
            f'النتائج المعروضة: {semantic_memory_list.count()}'
            + (f' / الإجمالي المحلي: {len(MEMORY_PLUS.items)}' if isinstance(getattr(MEMORY_PLUS, 'items', None), list) else '')
        )
    except Exception as error:
        semantic_memory_delete_button.setEnabled(False)
        semantic_memory_export_button.setEnabled(False)
        semantic_memory_feedback.setText(f'تعذر قراءة الذاكرة الدلالية: {type(error).__name__}')
