# -*- coding: utf-8 -*-
"""اختبارات مساحة providers_deepseek_client (عميل DeepSeek) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.providers_deepseek_client.providers_deepseek_client_%03d'

from modules.functional.providers_deepseek_client.providers_deepseek_client_001 import DeepSeek01  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_002 import DeepSeek02  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_003 import DeepSeek03  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_004 import DeepSeek04  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_005 import DeepSeek05  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_006 import DeepSeek06  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_007 import DeepSeek07  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_008 import DeepSeek08  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_009 import DeepSeek09  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_010 import DeepSeek10  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_011 import DeepSeek11  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_012 import DeepSeek12  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_013 import DeepSeek13  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_014 import DeepSeek14  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_015 import DeepSeek15  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_016 import DeepSeek16  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_017 import DeepSeek17  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_018 import DeepSeek18  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_019 import DeepSeek19  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_020 import DeepSeek20  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_021 import DeepSeek21  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_022 import DeepSeek22  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_023 import DeepSeek23  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_024 import DeepSeek24  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_025 import DeepSeek25  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_026 import DeepSeek26  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_027 import DeepSeek27  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_028 import DeepSeek28  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_029 import DeepSeek29  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_030 import DeepSeek30  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_031 import DeepSeek31  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_032 import DeepSeek32  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_033 import DeepSeek33  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_034 import DeepSeek34  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_035 import DeepSeek35  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_036 import DeepSeek36  # noqa: F401
from modules.functional.providers_deepseek_client.providers_deepseek_client_001 import PROVIDER_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_providers_deepseek_client_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_providers_deepseek_client_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = PROVIDER_STATES
    obj = mod.DeepSeek01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.DeepSeek01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_providers_deepseek_client_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_providers_deepseek_client_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_providers_deepseek_client_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.DeepSeek02()
    snap = obj.to_dict()
    obj2 = mod.DeepSeek02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_providers_deepseek_client_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.DeepSeek03()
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

