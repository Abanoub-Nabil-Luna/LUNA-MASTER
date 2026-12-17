# -*- coding: utf-8 -*-
"""اختبارات مساحة agents_task_lifecycle (دورة حياة مهام الوكلاء) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.agents_task_lifecycle.agents_task_lifecycle_%03d'

from modules.functional.agents_task_lifecycle.agents_task_lifecycle_001 import Task01  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_002 import Task02  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_003 import Task03  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_004 import Task04  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_005 import Task05  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_006 import Task06  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_007 import Task07  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_008 import Task08  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_009 import Task09  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_010 import Task10  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_011 import Task11  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_012 import Task12  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_013 import Task13  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_014 import Task14  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_015 import Task15  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_016 import Task16  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_017 import Task17  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_018 import Task18  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_019 import Task19  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_020 import Task20  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_021 import Task21  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_022 import Task22  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_023 import Task23  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_024 import Task24  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_025 import Task25  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_026 import Task26  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_027 import Task27  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_028 import Task28  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_029 import Task29  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_030 import Task30  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_031 import Task31  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_032 import Task32  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_033 import Task33  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_034 import Task34  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_035 import Task35  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_036 import Task36  # noqa: F401
from modules.functional.agents_task_lifecycle.agents_task_lifecycle_001 import TASK_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_agents_task_lifecycle_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_agents_task_lifecycle_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = TASK_STATES
    obj = mod.Task01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Task01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_agents_task_lifecycle_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_agents_task_lifecycle_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_agents_task_lifecycle_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Task02()
    snap = obj.to_dict()
    obj2 = mod.Task02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_agents_task_lifecycle_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Task03()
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

