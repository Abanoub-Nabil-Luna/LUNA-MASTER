# -*- coding: utf-8 -*-
"""طبقة توافق (المرحلة 3، دفعة 22 — مجال foundation): التنفيذ الحقيقي في core_foundation/veio_session_event_store.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`veio_session_event_store` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.core_foundation.veio_session_event_store')
sys.modules['core_foundation.veio_session_event_store'] = _impl
sys.modules[__name__] = _impl
