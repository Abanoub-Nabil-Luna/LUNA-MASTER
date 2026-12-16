# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 3، دفعة 23 — مجال voice): التنفيذ الحقيقي في core_voice/loky_voice_services.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`loky_voice_services` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج. الحزمة الفيزيائية core_voice/ مقصودة:
تجنّب حجب حزمة modules/voice الحقيقية عندما تكون modules/core
على sys.path (نفس سبب core_foundation/).
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.core_voice.loky_voice_services')
sys.modules['core_voice.loky_voice_services'] = _impl
sys.modules[__name__] = _impl
