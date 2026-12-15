# -*- coding: utf-8 -*-
"""Compatibility module for the integrations-owned app credential store.

The application imports the historical flat name `app_credentials`. Keep
that public import stable while the implementation remains in integrations.
"""
import importlib
import sys

_impl = importlib.import_module("integrations.app_credentials")
sys.modules[__name__] = _impl
