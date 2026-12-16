# -*- coding: utf-8 -*-
"""طبقة توافق (مجال providers): التنفيذ الحقيقي في providers/provider_registry.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`provider_registry` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ
نفسه — فتبقى الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو
كان الملف في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.providers.provider_registry')
sys.modules['providers.provider_registry'] = _impl
sys.modules[__name__] = _impl
