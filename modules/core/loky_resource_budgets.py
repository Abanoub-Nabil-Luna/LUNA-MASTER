# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 3، دفعة 23 — مجال safety): التنفيذ الحقيقي في safety/loky_resource_budgets.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`loky_resource_budgets` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.safety.loky_resource_budgets')
sys.modules['safety.loky_resource_budgets'] = _impl
sys.modules[__name__] = _impl
