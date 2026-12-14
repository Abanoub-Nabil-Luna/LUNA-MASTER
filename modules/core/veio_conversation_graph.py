# -*- coding: utf-8 -*-
"""طبقة توافق: التنفيذ الحقيقي في agents/veio_conversation_graph.py — الاسم المسطّح القديم
يُسجَّل في sys.modules ككائن وحدة التنفيذ نفسه بلا أي ازدواج."""
import importlib
import sys

_impl = importlib.import_module('agents.veio_conversation_graph')
sys.modules[__name__] = _impl
