# -*- coding: utf-8 -*-
"""اختبارات مساحة ui_a11y_focus (إتاحة الواجهة والتركيز) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.ui_a11y_focus.ui_a11y_focus_%03d'

from modules.functional.ui_a11y_focus.ui_a11y_focus_001 import Focus01  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_002 import Focus02  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_003 import Focus03  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_004 import Focus04  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_005 import Focus05  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_006 import Focus06  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_007 import Focus07  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_008 import Focus08  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_009 import Focus09  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_010 import Focus10  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_011 import Focus11  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_012 import Focus12  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_013 import Focus13  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_014 import Focus14  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_015 import Focus15  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_016 import Focus16  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_017 import Focus17  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_018 import Focus18  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_019 import Focus19  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_020 import Focus20  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_021 import Focus21  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_022 import Focus22  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_023 import Focus23  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_024 import Focus24  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_025 import Focus25  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_026 import Focus26  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_027 import Focus27  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_028 import Focus28  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_029 import Focus29  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_030 import Focus30  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_031 import Focus31  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_032 import Focus32  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_033 import Focus33  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_034 import Focus34  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_035 import Focus35  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_036 import Focus36  # noqa: F401
from modules.functional.ui_a11y_focus.ui_a11y_focus_001 import BINDING_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_ui_a11y_focus_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_ui_a11y_focus_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = BINDING_STATES
    obj = mod.Focus01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Focus01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_ui_a11y_focus_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_ui_a11y_focus_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_ui_a11y_focus_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Focus02()
    snap = obj.to_dict()
    obj2 = mod.Focus02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_ui_a11y_focus_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Focus03()
    skip = set(dir(QObject)) | set(dir(object))
    names = [n for n in dir(obj) if not n.startswith('_') and n not in skip
             and n not in ('table', 'set_state', 'to_dict', 'from_dict')
             and callable(getattr(obj, n))]
    assert len(names) >= 15
    for n in names[:8]:
        fn = getattr(obj, n)
        r1 = fn(7, 50)
        r2 = fn(7, 50)
        assert r1 == r2, n

