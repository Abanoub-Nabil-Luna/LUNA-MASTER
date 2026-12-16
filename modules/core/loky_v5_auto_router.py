# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 3، دفعة 17 — مجال providers): التنفيذ الحقيقي في providers/loky_v5_auto_router.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`loky_v5_auto_router` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.providers.loky_v5_auto_router')
sys.modules['providers.loky_v5_auto_router'] = _impl
sys.modules[__name__] = _impl
