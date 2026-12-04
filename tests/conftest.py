# -*- coding: utf-8 -*-
"""Shared pytest fixtures for the LUNA-MASTER test suite.

Centralized test isolation for the global central-permission gate
(``luna_gate``): the gate is a module-global configured once by the
application at startup, so every test must start from a clean state and
must never leak a configured gate into another test.

Previously three test modules defined their own copies of this autouse
reset fixture; it now lives here once and applies to the whole suite
(safe: ``luna_gate.configure(None)`` is idempotent, and module-level
fixtures that *configure* a gate still run after this one sets up and
tear down before it).
"""
from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _luna_gate_isolated():
    """عزل حالة luna_gate العامة بين الاختبارات — بلا بوابة بعد كل اختبار."""
    yield
    try:
        import luna_gate
    except ImportError:
        return  # suite context without the core modules on sys.path
    luna_gate.configure(None)
