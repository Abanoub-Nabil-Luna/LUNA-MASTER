# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 3، دفعة 23 — مجال vision): التنفيذ الحقيقي في core_vision/lok_visual_avatar.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`lok_visual_avatar` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج. الحزمة الفيزيائية core_vision/ مقصودة:
تجنّب حجب حزمة modules/vision الحقيقية عندما تكون modules/core
على sys.path (نفس سبب core_foundation/).
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.core_vision.lok_visual_avatar')
sys.modules['core_vision.lok_visual_avatar'] = _impl
sys.modules[__name__] = _impl
