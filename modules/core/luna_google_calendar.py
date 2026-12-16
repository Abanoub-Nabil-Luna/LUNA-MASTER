# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 3، دفعة 23 — مجال integrations): التنفيذ الحقيقي في integrations/luna_google_calendar.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`luna_google_calendar` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.integrations.luna_google_calendar')
sys.modules['integrations.luna_google_calendar'] = _impl
sys.modules[__name__] = _impl
