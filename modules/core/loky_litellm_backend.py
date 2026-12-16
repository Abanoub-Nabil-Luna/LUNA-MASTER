# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 3، دفعة 16 — مجال providers): التنفيذ الحقيقي في providers/loky_litellm_backend.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`loky_litellm_backend` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.providers.loky_litellm_backend')
sys.modules['providers.loky_litellm_backend'] = _impl
sys.modules[__name__] = _impl
