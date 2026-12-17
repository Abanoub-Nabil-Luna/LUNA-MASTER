# -*- coding: utf-8 -*-
"""اختبارات مساحة memory_episodic_index (فهرس الذكريات الطبيعية) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.memory_episodic_index.memory_episodic_index_%03d'

from modules.functional.memory_episodic_index.memory_episodic_index_001 import Episode01  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_002 import Episode02  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_003 import Episode03  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_004 import Episode04  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_005 import Episode05  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_006 import Episode06  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_007 import Episode07  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_008 import Episode08  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_009 import Episode09  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_010 import Episode10  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_011 import Episode11  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_012 import Episode12  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_013 import Episode13  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_014 import Episode14  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_015 import Episode15  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_016 import Episode16  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_017 import Episode17  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_018 import Episode18  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_019 import Episode19  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_020 import Episode20  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_021 import Episode21  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_022 import Episode22  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_023 import Episode23  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_024 import Episode24  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_025 import Episode25  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_026 import Episode26  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_027 import Episode27  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_028 import Episode28  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_029 import Episode29  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_030 import Episode30  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_031 import Episode31  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_032 import Episode32  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_033 import Episode33  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_034 import Episode34  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_035 import Episode35  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_036 import Episode36  # noqa: F401
from modules.functional.memory_episodic_index.memory_episodic_index_001 import EPISODE_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_memory_episodic_index_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_memory_episodic_index_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = EPISODE_STATES
    obj = mod.Episode01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Episode01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_memory_episodic_index_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_memory_episodic_index_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_memory_episodic_index_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Episode02()
    snap = obj.to_dict()
    obj2 = mod.Episode02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_memory_episodic_index_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Episode03()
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

