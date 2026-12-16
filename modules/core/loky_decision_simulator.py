# -*- coding: utf-8 -*-
"""طبقة توافق (الدفعة 4 — مجال features): التنفيذ الحقيقي في features/loky_decision_simulator.py.

هذا الملف ليس غلافًا بالنسخ بل توجيه وحدة: الاسم المسطّح القديم
`loky_decision_simulator` يُسجَّل في sys.modules ليكون هو كائن وحدة التنفيذ نفسه —
فتبقى الهوية والحالة و`__doc__` و`monkeypatch.setattr` تعمل كما لو كان الملف
في مكانه الأصلي، بلا أي ازدواج.
"""
import importlib
import sys

_impl = importlib.import_module('modules.core.features.loky_decision_simulator')
sys.modules['features.loky_decision_simulator'] = _impl
sys.modules[__name__] = _impl
