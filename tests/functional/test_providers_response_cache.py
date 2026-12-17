# -*- coding: utf-8 -*-
"""اختبارات مساحة providers_response_cache (خزين ردود المزودين) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.providers_response_cache.providers_response_cache_%03d'

from modules.functional.providers_response_cache.providers_response_cache_001 import Cache01  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_002 import Cache02  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_003 import Cache03  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_004 import Cache04  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_005 import Cache05  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_006 import Cache06  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_007 import Cache07  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_008 import Cache08  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_009 import Cache09  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_010 import Cache10  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_011 import Cache11  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_012 import Cache12  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_013 import Cache13  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_014 import Cache14  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_015 import Cache15  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_016 import Cache16  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_017 import Cache17  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_018 import Cache18  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_019 import Cache19  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_020 import Cache20  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_021 import Cache21  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_022 import Cache22  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_023 import Cache23  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_024 import Cache24  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_025 import Cache25  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_026 import Cache26  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_027 import Cache27  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_028 import Cache28  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_029 import Cache29  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_030 import Cache30  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_031 import Cache31  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_032 import Cache32  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_033 import Cache33  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_034 import Cache34  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_035 import Cache35  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_036 import Cache36  # noqa: F401
from modules.functional.providers_response_cache.providers_response_cache_001 import PROVIDER_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_providers_response_cache_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_providers_response_cache_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = PROVIDER_STATES
    obj = mod.Cache01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Cache01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_providers_response_cache_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_providers_response_cache_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_providers_response_cache_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Cache02()
    snap = obj.to_dict()
    obj2 = mod.Cache02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_providers_response_cache_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Cache03()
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

