# -*- coding: utf-8 -*-
"""اختبارات مساحة projects_context_recall (استرجاع سياق المشاريع) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.projects_context_recall.projects_context_recall_%03d'

from modules.functional.projects_context_recall.projects_context_recall_001 import Recall01  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_002 import Recall02  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_003 import Recall03  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_004 import Recall04  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_005 import Recall05  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_006 import Recall06  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_007 import Recall07  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_008 import Recall08  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_009 import Recall09  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_010 import Recall10  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_011 import Recall11  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_012 import Recall12  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_013 import Recall13  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_014 import Recall14  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_015 import Recall15  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_016 import Recall16  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_017 import Recall17  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_018 import Recall18  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_019 import Recall19  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_020 import Recall20  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_021 import Recall21  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_022 import Recall22  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_023 import Recall23  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_024 import Recall24  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_025 import Recall25  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_026 import Recall26  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_027 import Recall27  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_028 import Recall28  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_029 import Recall29  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_030 import Recall30  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_031 import Recall31  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_032 import Recall32  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_033 import Recall33  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_034 import Recall34  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_035 import Recall35  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_036 import Recall36  # noqa: F401
from modules.functional.projects_context_recall.projects_context_recall_001 import RECALL_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_projects_context_recall_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_projects_context_recall_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = RECALL_STATES
    obj = mod.Recall01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Recall01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_projects_context_recall_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_projects_context_recall_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_projects_context_recall_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Recall02()
    snap = obj.to_dict()
    obj2 = mod.Recall02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_projects_context_recall_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Recall03()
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

