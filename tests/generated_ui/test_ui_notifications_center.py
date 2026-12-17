# -*- coding: utf-8 -*-
"""اختبارات مولّدة لحزمة واجهة مركز التنبيهات — synthetic: true.

تغطي: الاستيراد الكامل، بناء كل widgets (offscreen)، وحتمية الـhelpers.
"""
import importlib
import pkgutil

import pytest
from PySide6.QtWidgets import QApplication

PKG = 'modules.ui.generated.notifications_center'


@pytest.fixture(scope='module')
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def _mods():
    pkg = importlib.import_module(PKG)
    return sorted(n for _, n, _ in pkgutil.iter_modules(pkg.__path__))


def test_area_modules_import():
    mods = _mods()
    assert len(mods) >= 20, mods
    for name in mods:
        mod = importlib.import_module(PKG + '.' + name)
        assert hasattr(mod, 'DEFAULTS')
        assert hasattr(mod, 'LABELS')
        assert mod.__doc__ and 'synthetic: true' in mod.__doc__


def test_area_helpers_deterministic():
    for name in _mods():
        mod = importlib.import_module(PKG + '.' + name)
        assert mod.clamp(5, 0, 3) == 3
        assert mod.clamp(-1, 0, 3) == 0
        assert mod.state_label(0) == mod.state_label(len(mod.STATES))
        assert mod.accent_color('غير موجود') == mod.accent_color('فيروزي')
        reports = [n for n in mod.__all__ if n.startswith('_report')]
        assert reports, name
        first = getattr(mod, reports[0])
        assert first() == first(), name


def test_area_widgets_build_and_behave(qapp):
    for name in _mods():
        mod = importlib.import_module(PKG + '.' + name)
        for cls_name in mod.__all__:
            cls = getattr(mod, cls_name)
            if not isinstance(cls, type):
                continue
            w = cls()
            assert w.objectName().startswith('luna_gen_')
            assert w.title() and w.summary()
            w.set_value('k', 7)
            assert w.value('k') == 7
            w.advance(3)
            before = w.progress.value()
            w.advance(0)
            assert w.progress.value() == before
            w.reset()
            assert w.entries() == dict(mod.DEFAULTS)
            w.deleteLater()
