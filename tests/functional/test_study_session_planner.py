# -*- coding: utf-8 -*-
"""اختبارات مساحة study_session_planner (مخطط جلسات الدراسة) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.study_session_planner.study_session_planner_%03d'

from modules.functional.study_session_planner.study_session_planner_001 import Planner01  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_002 import Planner02  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_003 import Planner03  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_004 import Planner04  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_005 import Planner05  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_006 import Planner06  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_007 import Planner07  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_008 import Planner08  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_009 import Planner09  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_010 import Planner10  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_011 import Planner11  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_012 import Planner12  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_013 import Planner13  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_014 import Planner14  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_015 import Planner15  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_016 import Planner16  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_017 import Planner17  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_018 import Planner18  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_019 import Planner19  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_020 import Planner20  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_021 import Planner21  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_022 import Planner22  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_023 import Planner23  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_024 import Planner24  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_025 import Planner25  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_026 import Planner26  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_027 import Planner27  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_028 import Planner28  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_029 import Planner29  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_030 import Planner30  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_031 import Planner31  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_032 import Planner32  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_033 import Planner33  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_034 import Planner34  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_035 import Planner35  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_036 import Planner36  # noqa: F401
from modules.functional.study_session_planner.study_session_planner_001 import SESSION_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_study_session_planner_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_study_session_planner_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = SESSION_STATES
    obj = mod.Planner01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Planner01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_study_session_planner_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_study_session_planner_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_study_session_planner_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Planner02()
    snap = obj.to_dict()
    obj2 = mod.Planner02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_study_session_planner_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Planner03()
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

