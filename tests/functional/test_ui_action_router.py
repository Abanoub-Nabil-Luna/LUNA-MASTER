# -*- coding: utf-8 -*-
"""اختبارات مساحة ui_action_router (راوتر إجراءات الواجهة) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.ui_action_router.ui_action_router_%03d'

from modules.functional.ui_action_router.ui_action_router_001 import Router01  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_002 import Router02  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_003 import Router03  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_004 import Router04  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_005 import Router05  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_006 import Router06  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_007 import Router07  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_008 import Router08  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_009 import Router09  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_010 import Router10  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_011 import Router11  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_012 import Router12  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_013 import Router13  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_014 import Router14  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_015 import Router15  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_016 import Router16  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_017 import Router17  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_018 import Router18  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_019 import Router19  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_020 import Router20  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_021 import Router21  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_022 import Router22  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_023 import Router23  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_024 import Router24  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_025 import Router25  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_026 import Router26  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_027 import Router27  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_028 import Router28  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_029 import Router29  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_030 import Router30  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_031 import Router31  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_032 import Router32  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_033 import Router33  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_034 import Router34  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_035 import Router35  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_036 import Router36  # noqa: F401
from modules.functional.ui_action_router.ui_action_router_001 import BINDING_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_ui_action_router_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_ui_action_router_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = BINDING_STATES
    obj = mod.Router01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Router01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_ui_action_router_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_ui_action_router_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_ui_action_router_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Router02()
    snap = obj.to_dict()
    obj2 = mod.Router02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_ui_action_router_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Router03()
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

