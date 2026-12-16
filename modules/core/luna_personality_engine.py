# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 6 — مجال ui_support): التنفيذ الحقيقي في ui_support/luna_personality_engine.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`luna_personality_engine` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.ui_support.luna_personality_engine')
sys.modules['ui_support.luna_personality_engine'] = _impl
sys.modules[__name__] = _impl
