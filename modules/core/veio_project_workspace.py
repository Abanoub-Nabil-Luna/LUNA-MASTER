# -*- coding: utf-8 -*-
"""طبقة توافق (مجال features): التنفيذ الحقيقي في features/veio_project_workspace.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`veio_project_workspace` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ
نفسه — فتبقى الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو
كان الملف في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.features.veio_project_workspace')
sys.modules['features.veio_project_workspace'] = _impl
sys.modules[__name__] = _impl
