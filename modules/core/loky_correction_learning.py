# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 3، دفعة 6): التنفيذ الحقيقي في memory/loky_correction_learning.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`loky_correction_learning` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.memory.loky_correction_learning')
sys.modules['memory.loky_correction_learning'] = _impl
sys.modules[__name__] = _impl
