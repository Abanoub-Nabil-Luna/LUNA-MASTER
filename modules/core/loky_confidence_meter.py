# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 3، دفعة 9 — مجال agents): التنفيذ الحقيقي في agents/loky_confidence_meter.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`loky_confidence_meter` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.agents.loky_confidence_meter')
sys.modules['agents.loky_confidence_meter'] = _impl
sys.modules[__name__] = _impl
