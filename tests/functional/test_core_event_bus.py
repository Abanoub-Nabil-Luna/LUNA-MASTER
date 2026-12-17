# -*- coding: utf-8 -*-
"""اختبارات مساحة core_event_bus (ناقل الأحداث المركزي) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.core_event_bus.core_event_bus_%03d'

from modules.functional.core_event_bus.core_event_bus_001 import Bus01  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_002 import Bus02  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_003 import Bus03  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_004 import Bus04  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_005 import Bus05  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_006 import Bus06  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_007 import Bus07  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_008 import Bus08  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_009 import Bus09  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_010 import Bus10  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_011 import Bus11  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_012 import Bus12  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_013 import Bus13  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_014 import Bus14  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_015 import Bus15  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_016 import Bus16  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_017 import Bus17  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_018 import Bus18  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_019 import Bus19  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_020 import Bus20  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_021 import Bus21  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_022 import Bus22  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_023 import Bus23  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_024 import Bus24  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_025 import Bus25  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_026 import Bus26  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_027 import Bus27  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_028 import Bus28  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_029 import Bus29  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_030 import Bus30  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_031 import Bus31  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_032 import Bus32  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_033 import Bus33  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_034 import Bus34  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_035 import Bus35  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_036 import Bus36  # noqa: F401
from modules.functional.core_event_bus.core_event_bus_001 import BUS_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_core_event_bus_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_core_event_bus_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = BUS_STATES
    obj = mod.Bus01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Bus01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_core_event_bus_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_core_event_bus_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_core_event_bus_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Bus02()
    snap = obj.to_dict()
    obj2 = mod.Bus02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_core_event_bus_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Bus03()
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

