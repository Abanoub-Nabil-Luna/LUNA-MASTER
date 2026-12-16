# -*- coding: utf-8 -*-
"""طبقة توافق (مجال integrations): التنفيذ الحقيقي في integrations/veio_link_transport.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`veio_link_transport` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ
نفسه — فتبقى الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو
كان الملف في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.integrations.veio_link_transport')
sys.modules['integrations.veio_link_transport'] = _impl
sys.modules[__name__] = _impl
