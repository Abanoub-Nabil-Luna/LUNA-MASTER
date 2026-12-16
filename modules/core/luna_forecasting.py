# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 3، دفعة 20 — مجال quality): التنفيذ الحقيقي في quality/luna_forecasting.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`luna_forecasting` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.quality.luna_forecasting')
sys.modules['quality.luna_forecasting'] = _impl
sys.modules[__name__] = _impl
