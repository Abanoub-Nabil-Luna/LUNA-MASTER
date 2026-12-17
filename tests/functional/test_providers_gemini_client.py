# -*- coding: utf-8 -*-
"""اختبارات مساحة providers_gemini_client (عميل Gemini) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.providers_gemini_client.providers_gemini_client_%03d'

from modules.functional.providers_gemini_client.providers_gemini_client_001 import Gemini01  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_002 import Gemini02  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_003 import Gemini03  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_004 import Gemini04  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_005 import Gemini05  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_006 import Gemini06  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_007 import Gemini07  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_008 import Gemini08  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_009 import Gemini09  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_010 import Gemini10  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_011 import Gemini11  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_012 import Gemini12  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_013 import Gemini13  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_014 import Gemini14  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_015 import Gemini15  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_016 import Gemini16  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_017 import Gemini17  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_018 import Gemini18  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_019 import Gemini19  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_020 import Gemini20  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_021 import Gemini21  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_022 import Gemini22  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_023 import Gemini23  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_024 import Gemini24  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_025 import Gemini25  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_026 import Gemini26  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_027 import Gemini27  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_028 import Gemini28  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_029 import Gemini29  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_030 import Gemini30  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_031 import Gemini31  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_032 import Gemini32  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_033 import Gemini33  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_034 import Gemini34  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_035 import Gemini35  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_036 import Gemini36  # noqa: F401
from modules.functional.providers_gemini_client.providers_gemini_client_001 import PROVIDER_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_providers_gemini_client_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_providers_gemini_client_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = PROVIDER_STATES
    obj = mod.Gemini01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Gemini01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_providers_gemini_client_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_providers_gemini_client_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_providers_gemini_client_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Gemini02()
    snap = obj.to_dict()
    obj2 = mod.Gemini02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_providers_gemini_client_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Gemini03()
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

