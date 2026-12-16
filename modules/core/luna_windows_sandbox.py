# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 3، دفعة 10 — مجال agents): التنفيذ الحقيقي في agents/luna_windows_sandbox.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`luna_windows_sandbox` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.agents.luna_windows_sandbox')
sys.modules['agents.luna_windows_sandbox'] = _impl
sys.modules[__name__] = _impl
