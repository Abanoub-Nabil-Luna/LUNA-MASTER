# -*- coding: utf-8 -*-
"""طبقة تكامل LUNA — bootstrap الحقيقي: سجل خدمات + أحداث + صلاحيات + جسر Qt.

هذه الطبقة الصغيرة (composition root) تملك كائنات الأساس وتسجّل الخدمات الحقيقية
الموجودة بالفعل (ModelRouter، ذاكرة سياق المحادثة) عبر مهايئات رقيقة — بلا إنشاء
نسخة ثانية من الموجّه وبلا استبدال تخزين JSON.

ملاحظة استيراد: `QtEventBridge` يحتاج مكتبات Qt النظام؛ في البيئات headless بلا
libglib (بعض حاويات CI على Linux) يفشل استيراد PySide6 — نُعيد None موثقًا بدل
كسر استيراد الطبقة كلها. على Windows/main.py يعمل الجسر كالمعتاد.
"""
from .bootstrap import AppFoundation, ConfigurationAdapter, ContextMemoryAdapter, RouterAdapter, SettingsAdapter
from .gates import ExecutionGate

try:
    from .bridge import QtEventBridge
except Exception:  # بيئة بلا مكتبات Qt النظام — الجسر غير متاح هنا فقط
    QtEventBridge = None

__all__ = [
    'AppFoundation', 'ConfigurationAdapter', 'ContextMemoryAdapter', 'RouterAdapter', 'SettingsAdapter',
    'ExecutionGate', 'QtEventBridge',
]
