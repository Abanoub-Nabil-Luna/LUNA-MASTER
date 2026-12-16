# -*- coding: utf-8 -*-
"""طبقة توافق (مجال integrations): التنفيذ الحقيقي في integrations/loky_office_com.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`loky_office_com` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.integrations.loky_office_com')
sys.modules['integrations.loky_office_com'] = _impl
sys.modules[__name__] = _impl
