# -*- coding: utf-8 -*-
"""اختبارات مساحة avatar_licensed_model (موديل الأفاتار المرخص) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.avatar_licensed_model.avatar_licensed_model_%03d'

from modules.functional.avatar_licensed_model.avatar_licensed_model_001 import Model01  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_002 import Model02  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_003 import Model03  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_004 import Model04  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_005 import Model05  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_006 import Model06  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_007 import Model07  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_008 import Model08  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_009 import Model09  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_010 import Model10  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_011 import Model11  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_012 import Model12  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_013 import Model13  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_014 import Model14  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_015 import Model15  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_016 import Model16  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_017 import Model17  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_018 import Model18  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_019 import Model19  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_020 import Model20  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_021 import Model21  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_022 import Model22  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_023 import Model23  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_024 import Model24  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_025 import Model25  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_026 import Model26  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_027 import Model27  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_028 import Model28  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_029 import Model29  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_030 import Model30  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_031 import Model31  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_032 import Model32  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_033 import Model33  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_034 import Model34  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_035 import Model35  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_036 import Model36  # noqa: F401
from modules.functional.avatar_licensed_model.avatar_licensed_model_001 import MODEL_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_avatar_licensed_model_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_avatar_licensed_model_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = MODEL_STATES
    obj = mod.Model01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Model01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_avatar_licensed_model_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_avatar_licensed_model_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_avatar_licensed_model_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Model02()
    snap = obj.to_dict()
    obj2 = mod.Model02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_avatar_licensed_model_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Model03()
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

