# -*- coding: utf-8 -*-
"""طبقة توافق (مجال features): التنفيذ الحقيقي في features/veio_artifact_workspace.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`veio_artifact_workspace` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ
نفسه — فتبقى الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو
كان الملف في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('features.veio_artifact_workspace')
sys.modules[__name__] = _impl
