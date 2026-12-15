# -*- coding: utf-8 -*-
"""طبقة توافق (مجال features): التنفيذ الحقيقي في features/veio_model_capabilities.py.

توجيه وحدة بلا نسخ: الاسم المسطّح `veio_model_capabilities` يُسجَّل في sys.modules ليكون
هو كائن وحدة التنفيذ نفسه — فتبقى الهوية والحالة و`__doc__`
و`monkeypatch.setattr` تعمل كما لو كان الملف في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('features.veio_model_capabilities')
sys.modules[__name__] = _impl
