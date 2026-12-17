# -*- coding: utf-8 -*-
"""اختبارات مساحة ci_quality_gates (بوابات جودة CI) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.ci_quality_gates.ci_quality_gates_%03d'

from modules.functional.ci_quality_gates.ci_quality_gates_001 import Gate01  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_002 import Gate02  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_003 import Gate03  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_004 import Gate04  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_005 import Gate05  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_006 import Gate06  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_007 import Gate07  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_008 import Gate08  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_009 import Gate09  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_010 import Gate10  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_011 import Gate11  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_012 import Gate12  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_013 import Gate13  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_014 import Gate14  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_015 import Gate15  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_016 import Gate16  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_017 import Gate17  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_018 import Gate18  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_019 import Gate19  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_020 import Gate20  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_021 import Gate21  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_022 import Gate22  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_023 import Gate23  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_024 import Gate24  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_025 import Gate25  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_026 import Gate26  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_027 import Gate27  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_028 import Gate28  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_029 import Gate29  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_030 import Gate30  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_031 import Gate31  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_032 import Gate32  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_033 import Gate33  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_034 import Gate34  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_035 import Gate35  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_036 import Gate36  # noqa: F401
from modules.functional.ci_quality_gates.ci_quality_gates_001 import GATE_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_ci_quality_gates_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_ci_quality_gates_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = GATE_STATES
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

def test_area_ci_quality_gates_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_ci_quality_gates_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_ci_quality_gates_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Gate02()
    snap = obj.to_dict()
    obj2 = mod.Gate02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_ci_quality_gates_methods_deterministic():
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

