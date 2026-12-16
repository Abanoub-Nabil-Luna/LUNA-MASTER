# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 3 — مجال features): التنفيذ الحقيقي في features/loky_document_diff.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`loky_document_diff` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.features.loky_document_diff')
sys.modules['features.loky_document_diff'] = _impl
sys.modules[__name__] = _impl
