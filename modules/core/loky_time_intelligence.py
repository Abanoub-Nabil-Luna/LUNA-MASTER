# -*- coding: utf-8 -*-
"""طبقة توافق (مجال features): التنفيذ الحقيقي في features/loky_time_intelligence.py.

توجيه وحدة بلا نسخ: الاسم المسطّح `loky_time_intelligence` يُسجَّل في sys.modules ليكون
هو كائن وحدة التنفيذ نفسه — فتبقى الهوية والحالة و`__doc__`
و`monkeypatch.setattr` تعمل كما لو كان الملف في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.features.loky_time_intelligence')
sys.modules['features.loky_time_intelligence'] = _impl
sys.modules[__name__] = _impl
