# -*- coding: utf-8 -*-
"""اختبارات مساحة study_spaced_repetition (التكرار المتباعد) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.study_spaced_repetition.study_spaced_repetition_%03d'

from modules.functional.study_spaced_repetition.study_spaced_repetition_001 import Scheduler01  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_002 import Scheduler02  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_003 import Scheduler03  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_004 import Scheduler04  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_005 import Scheduler05  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_006 import Scheduler06  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_007 import Scheduler07  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_008 import Scheduler08  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_009 import Scheduler09  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_010 import Scheduler10  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_011 import Scheduler11  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_012 import Scheduler12  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_013 import Scheduler13  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_014 import Scheduler14  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_015 import Scheduler15  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_016 import Scheduler16  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_017 import Scheduler17  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_018 import Scheduler18  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_019 import Scheduler19  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_020 import Scheduler20  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_021 import Scheduler21  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_022 import Scheduler22  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_023 import Scheduler23  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_024 import Scheduler24  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_025 import Scheduler25  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_026 import Scheduler26  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_027 import Scheduler27  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_028 import Scheduler28  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_029 import Scheduler29  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_030 import Scheduler30  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_031 import Scheduler31  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_032 import Scheduler32  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_033 import Scheduler33  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_034 import Scheduler34  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_035 import Scheduler35  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_036 import Scheduler36  # noqa: F401
from modules.functional.study_spaced_repetition.study_spaced_repetition_001 import SESSION_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_study_spaced_repetition_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_study_spaced_repetition_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = SESSION_STATES
    obj = mod.Scheduler01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Scheduler01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_study_spaced_repetition_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_study_spaced_repetition_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_study_spaced_repetition_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Scheduler02()
    snap = obj.to_dict()
    obj2 = mod.Scheduler02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_study_spaced_repetition_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Scheduler03()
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

