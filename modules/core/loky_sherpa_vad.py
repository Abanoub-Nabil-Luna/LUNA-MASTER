# -*- coding: utf-8 -*-
"""طبقة توافق (مجال voice): التنفيذ الحقيقي في core_voice/loky_sherpa_vad.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`loky_sherpa_vad` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.core_voice.loky_sherpa_vad')
sys.modules['core_voice.loky_sherpa_vad'] = _impl
sys.modules[__name__] = _impl
