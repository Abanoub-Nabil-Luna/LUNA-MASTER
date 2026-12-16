# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 3، دفعة 20 — مجال quality): التنفيذ الحقيقي في quality/loky_hidden_dependencies.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`loky_hidden_dependencies` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.quality.loky_hidden_dependencies')
sys.modules['quality.loky_hidden_dependencies'] = _impl
sys.modules[__name__] = _impl
