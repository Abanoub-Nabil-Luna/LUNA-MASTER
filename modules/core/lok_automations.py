# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 3، foundation batch 21): التنفيذ الحقيقي في core_foundation/lok_automations.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`lok_automations` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.core_foundation.lok_automations')
sys.modules['core_foundation.lok_automations'] = _impl
sys.modules[__name__] = _impl
