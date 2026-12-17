# -*- coding: utf-8 -*-
"""اختبارات مساحة agents_capability_gate (بوابة قدرات الوكلاء) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.agents_capability_gate.agents_capability_gate_%03d'

from modules.functional.agents_capability_gate.agents_capability_gate_001 import Gate01  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_002 import Gate02  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_003 import Gate03  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_004 import Gate04  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_005 import Gate05  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_006 import Gate06  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_007 import Gate07  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_008 import Gate08  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_009 import Gate09  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_010 import Gate10  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_011 import Gate11  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_012 import Gate12  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_013 import Gate13  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_014 import Gate14  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_015 import Gate15  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_016 import Gate16  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_017 import Gate17  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_018 import Gate18  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_019 import Gate19  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_020 import Gate20  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_021 import Gate21  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_022 import Gate22  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_023 import Gate23  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_024 import Gate24  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_025 import Gate25  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_026 import Gate26  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_027 import Gate27  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_028 import Gate28  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_029 import Gate29  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_030 import Gate30  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_031 import Gate31  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_032 import Gate32  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_033 import Gate33  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_034 import Gate34  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_035 import Gate35  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_036 import Gate36  # noqa: F401
from modules.functional.agents_capability_gate.agents_capability_gate_001 import TASK_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_agents_capability_gate_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_agents_capability_gate_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = TASK_STATES
    obj = mod.Gate01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Gate01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_agents_capability_gate_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_agents_capability_gate_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_agents_capability_gate_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Gate02()
    snap = obj.to_dict()
    obj2 = mod.Gate02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_agents_capability_gate_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Gate03()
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

