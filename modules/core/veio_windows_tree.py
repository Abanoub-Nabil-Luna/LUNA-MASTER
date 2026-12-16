# -*- coding: utf-8 -*-
"""طبقة توافق (مجال agents): التنفيذ الحقيقي في agents/veio_windows_tree.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح
`veio_windows_tree` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه — فتبقى
الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.agents.veio_windows_tree')
sys.modules['agents.veio_windows_tree'] = _impl
sys.modules[__name__] = _impl
