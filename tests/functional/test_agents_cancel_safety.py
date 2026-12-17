# -*- coding: utf-8 -*-
"""اختبارات مساحة agents_cancel_safety (أمان إلغاء المهام) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.agents_cancel_safety.agents_cancel_safety_%03d'

from modules.functional.agents_cancel_safety.agents_cancel_safety_001 import Cancel01  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_002 import Cancel02  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_003 import Cancel03  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_004 import Cancel04  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_005 import Cancel05  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_006 import Cancel06  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_007 import Cancel07  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_008 import Cancel08  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_009 import Cancel09  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_010 import Cancel10  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_011 import Cancel11  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_012 import Cancel12  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_013 import Cancel13  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_014 import Cancel14  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_015 import Cancel15  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_016 import Cancel16  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_017 import Cancel17  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_018 import Cancel18  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_019 import Cancel19  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_020 import Cancel20  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_021 import Cancel21  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_022 import Cancel22  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_023 import Cancel23  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_024 import Cancel24  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_025 import Cancel25  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_026 import Cancel26  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_027 import Cancel27  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_028 import Cancel28  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_029 import Cancel29  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_030 import Cancel30  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_031 import Cancel31  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_032 import Cancel32  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_033 import Cancel33  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_034 import Cancel34  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_035 import Cancel35  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_036 import Cancel36  # noqa: F401
from modules.functional.agents_cancel_safety.agents_cancel_safety_001 import TASK_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_agents_cancel_safety_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_agents_cancel_safety_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = TASK_STATES
    obj = mod.Cancel01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Cancel01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_agents_cancel_safety_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_agents_cancel_safety_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_agents_cancel_safety_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Cancel02()
    snap = obj.to_dict()
    obj2 = mod.Cancel02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_agents_cancel_safety_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Cancel03()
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

