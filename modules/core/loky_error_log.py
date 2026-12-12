# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 3، foundation batch 21): التنفيذ الحقيقي في core_foundation/loky_error_log.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`loky_error_log` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('core_foundation.loky_error_log')
sys.modules[__name__] = _impl
