# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 3، quality batch 21): التنفيذ الحقيقي في quality/luna_accuracy.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`luna_accuracy` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.quality.luna_accuracy')
sys.modules['quality.luna_accuracy'] = _impl
sys.modules[__name__] = _impl
