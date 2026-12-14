# -*- coding: utf-8 -*-
"""طبقة توافق: التنفيذ الحقيقي في agents/veio_control_lock.py — الاسم المسطّح القديم
يُسجَّل في sys.modules ككائن وحدة التنفيذ نفسه بلا أي ازدواج."""
import importlib
import sys

_impl = importlib.import_module('agents.veio_control_lock')
sys.modules[__name__] = _impl
