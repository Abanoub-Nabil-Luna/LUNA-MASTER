# -*- coding: utf-8 -*-
"""اختبارات مساحة ui_bindings_wiring (ربط مكونات الواجهة) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.ui_bindings_wiring.ui_bindings_wiring_%03d'

from modules.functional.ui_bindings_wiring.ui_bindings_wiring_001 import Binding01  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_002 import Binding02  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_003 import Binding03  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_004 import Binding04  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_005 import Binding05  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_006 import Binding06  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_007 import Binding07  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_008 import Binding08  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_009 import Binding09  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_010 import Binding10  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_011 import Binding11  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_012 import Binding12  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_013 import Binding13  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_014 import Binding14  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_015 import Binding15  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_016 import Binding16  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_017 import Binding17  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_018 import Binding18  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_019 import Binding19  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_020 import Binding20  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_021 import Binding21  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_022 import Binding22  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_023 import Binding23  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_024 import Binding24  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_025 import Binding25  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_026 import Binding26  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_027 import Binding27  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_028 import Binding28  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_029 import Binding29  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_030 import Binding30  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_031 import Binding31  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_032 import Binding32  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_033 import Binding33  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_034 import Binding34  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_035 import Binding35  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_036 import Binding36  # noqa: F401
from modules.functional.ui_bindings_wiring.ui_bindings_wiring_001 import BINDING_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_ui_bindings_wiring_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_ui_bindings_wiring_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = BINDING_STATES
    obj = mod.Binding01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Binding01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_ui_bindings_wiring_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_ui_bindings_wiring_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_ui_bindings_wiring_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Binding02()
    snap = obj.to_dict()
    obj2 = mod.Binding02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_ui_bindings_wiring_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Binding03()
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

