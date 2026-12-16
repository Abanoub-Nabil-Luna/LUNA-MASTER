# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 3، دفعة 7): التنفيذ الحقيقي في memory/loky_memory_mem0.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`loky_memory_mem0` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.memory.loky_memory_mem0')
sys.modules['memory.loky_memory_mem0'] = _impl
sys.modules[__name__] = _impl
