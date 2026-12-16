# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 3، دفعة 9 — مجال agents): التنفيذ الحقيقي في agents/loky_automation_planner.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`loky_automation_planner` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.agents.loky_automation_planner')
sys.modules['agents.loky_automation_planner'] = _impl
sys.modules[__name__] = _impl
