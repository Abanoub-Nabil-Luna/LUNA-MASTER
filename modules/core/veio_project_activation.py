# -*- coding: utf-8 -*-
"""طبقة توافق (مجال features): التنفيذ الحقيقي في features/veio_project_activation.py.

توجيه وحدة بلا نسخ: الاسم المسطّح `veio_project_activation` يُسجَّل في sys.modules ليكون
هو كائن وحدة التنفيذ نفسه — فتبقى الهوية والحالة و`__doc__`
و`monkeypatch.setattr` تعمل كما لو كان الملف في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.features.veio_project_activation')
sys.modules['features.veio_project_activation'] = _impl
sys.modules[__name__] = _impl
