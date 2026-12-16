# -*- coding: utf-8 -*-
"""طبقة توافق (مجال agents): التنفيذ الحقيقي في agents/luna_browser_sessions.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`luna_browser_sessions` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.agents.luna_browser_sessions')
sys.modules['agents.luna_browser_sessions'] = _impl
sys.modules[__name__] = _impl
