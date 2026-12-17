# -*- coding: utf-8 -*-
"""اختبارات مساحة providers_rate_limits (حدود معدل المزودين) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.providers_rate_limits.providers_rate_limits_%03d'

from modules.functional.providers_rate_limits.providers_rate_limits_001 import Limiter01  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_002 import Limiter02  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_003 import Limiter03  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_004 import Limiter04  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_005 import Limiter05  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_006 import Limiter06  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_007 import Limiter07  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_008 import Limiter08  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_009 import Limiter09  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_010 import Limiter10  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_011 import Limiter11  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_012 import Limiter12  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_013 import Limiter13  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_014 import Limiter14  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_015 import Limiter15  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_016 import Limiter16  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_017 import Limiter17  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_018 import Limiter18  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_019 import Limiter19  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_020 import Limiter20  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_021 import Limiter21  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_022 import Limiter22  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_023 import Limiter23  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_024 import Limiter24  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_025 import Limiter25  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_026 import Limiter26  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_027 import Limiter27  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_028 import Limiter28  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_029 import Limiter29  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_030 import Limiter30  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_031 import Limiter31  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_032 import Limiter32  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_033 import Limiter33  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_034 import Limiter34  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_035 import Limiter35  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_036 import Limiter36  # noqa: F401
from modules.functional.providers_rate_limits.providers_rate_limits_001 import PROVIDER_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_providers_rate_limits_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_providers_rate_limits_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = PROVIDER_STATES
    obj = mod.Limiter01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Limiter01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_providers_rate_limits_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_providers_rate_limits_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_providers_rate_limits_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Limiter02()
    snap = obj.to_dict()
    obj2 = mod.Limiter02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_providers_rate_limits_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Limiter03()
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

