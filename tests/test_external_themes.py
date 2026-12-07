# -*- coding: utf-8 -*-
"""الثيمات الخارجية: أسماء معروفة فقط، ورسائل عربية عند فقدان الحزمة."""
import sys

import pytest

from luna_design.external import EXTERNAL_THEMES, apply_external, is_external_theme


def test_known_external_names():
    assert is_external_theme('material-dark')
    assert is_external_theme('darktheme-light')
    assert not is_external_theme('frost')
    assert not is_external_theme('hacked-theme')


def test_unknown_theme_rejected():
    class FakeApp:
        pass

    with pytest.raises(ValueError, match='ثيم خارجي غير معروف'):
        apply_external(FakeApp(), 'not-a-theme')


def test_missing_package_raises_arabic_error(monkeypatch):
    class FakeApp:
        pass

    monkeypatch.setitem(sys.modules, 'qt_material', None)
    monkeypatch.delenv('VEIO_EXTERNAL_THEME', raising=False)
    with pytest.raises(RuntimeError, match='حزمة اختيارية غير مثبتة'):
        apply_external(FakeApp(), 'material-dark')
