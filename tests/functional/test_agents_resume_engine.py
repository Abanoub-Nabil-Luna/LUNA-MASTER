# -*- coding: utf-8 -*-
"""اختبارات مساحة agents_resume_engine (محرك استعادة المهام) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.agents_resume_engine.agents_resume_engine_%03d'

from modules.functional.agents_resume_engine.agents_resume_engine_001 import Resume01  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_002 import Resume02  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_003 import Resume03  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_004 import Resume04  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_005 import Resume05  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_006 import Resume06  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_007 import Resume07  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_008 import Resume08  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_009 import Resume09  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_010 import Resume10  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_011 import Resume11  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_012 import Resume12  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_013 import Resume13  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_014 import Resume14  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_015 import Resume15  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_016 import Resume16  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_017 import Resume17  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_018 import Resume18  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_019 import Resume19  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_020 import Resume20  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_021 import Resume21  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_022 import Resume22  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_023 import Resume23  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_024 import Resume24  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_025 import Resume25  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_026 import Resume26  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_027 import Resume27  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_028 import Resume28  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_029 import Resume29  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_030 import Resume30  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_031 import Resume31  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_032 import Resume32  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_033 import Resume33  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_034 import Resume34  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_035 import Resume35  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_036 import Resume36  # noqa: F401
from modules.functional.agents_resume_engine.agents_resume_engine_001 import TASK_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_agents_resume_engine_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_agents_resume_engine_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = TASK_STATES
    obj = mod.Resume01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Resume01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_agents_resume_engine_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_agents_resume_engine_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_agents_resume_engine_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Resume02()
    snap = obj.to_dict()
    obj2 = mod.Resume02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_agents_resume_engine_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Resume03()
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

