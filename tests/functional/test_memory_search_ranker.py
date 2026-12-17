# -*- coding: utf-8 -*-
"""اختبارات مساحة memory_search_ranker (مُرتّب بحث الذاكرة) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.memory_search_ranker.memory_search_ranker_%03d'

from modules.functional.memory_search_ranker.memory_search_ranker_001 import Ranker01  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_002 import Ranker02  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_003 import Ranker03  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_004 import Ranker04  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_005 import Ranker05  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_006 import Ranker06  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_007 import Ranker07  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_008 import Ranker08  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_009 import Ranker09  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_010 import Ranker10  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_011 import Ranker11  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_012 import Ranker12  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_013 import Ranker13  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_014 import Ranker14  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_015 import Ranker15  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_016 import Ranker16  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_017 import Ranker17  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_018 import Ranker18  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_019 import Ranker19  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_020 import Ranker20  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_021 import Ranker21  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_022 import Ranker22  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_023 import Ranker23  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_024 import Ranker24  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_025 import Ranker25  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_026 import Ranker26  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_027 import Ranker27  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_028 import Ranker28  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_029 import Ranker29  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_030 import Ranker30  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_031 import Ranker31  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_032 import Ranker32  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_033 import Ranker33  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_034 import Ranker34  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_035 import Ranker35  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_036 import Ranker36  # noqa: F401
from modules.functional.memory_search_ranker.memory_search_ranker_001 import EPISODE_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_memory_search_ranker_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_memory_search_ranker_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = EPISODE_STATES
    obj = mod.Ranker01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Ranker01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_memory_search_ranker_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_memory_search_ranker_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_memory_search_ranker_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Ranker02()
    snap = obj.to_dict()
    obj2 = mod.Ranker02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_memory_search_ranker_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Ranker03()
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

