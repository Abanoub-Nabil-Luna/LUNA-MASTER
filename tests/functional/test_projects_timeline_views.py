# -*- coding: utf-8 -*-
"""اختبارات مساحة projects_timeline_views (عرضات الخط الزمني) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.projects_timeline_views.projects_timeline_views_%03d'

from modules.functional.projects_timeline_views.projects_timeline_views_001 import Timeline01  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_002 import Timeline02  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_003 import Timeline03  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_004 import Timeline04  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_005 import Timeline05  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_006 import Timeline06  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_007 import Timeline07  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_008 import Timeline08  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_009 import Timeline09  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_010 import Timeline10  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_011 import Timeline11  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_012 import Timeline12  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_013 import Timeline13  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_014 import Timeline14  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_015 import Timeline15  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_016 import Timeline16  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_017 import Timeline17  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_018 import Timeline18  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_019 import Timeline19  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_020 import Timeline20  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_021 import Timeline21  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_022 import Timeline22  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_023 import Timeline23  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_024 import Timeline24  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_025 import Timeline25  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_026 import Timeline26  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_027 import Timeline27  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_028 import Timeline28  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_029 import Timeline29  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_030 import Timeline30  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_031 import Timeline31  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_032 import Timeline32  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_033 import Timeline33  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_034 import Timeline34  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_035 import Timeline35  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_036 import Timeline36  # noqa: F401
from modules.functional.projects_timeline_views.projects_timeline_views_001 import RECALL_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_projects_timeline_views_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_projects_timeline_views_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = RECALL_STATES
    obj = mod.Timeline01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Timeline01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_projects_timeline_views_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_projects_timeline_views_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_projects_timeline_views_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Timeline02()
    snap = obj.to_dict()
    obj2 = mod.Timeline02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_projects_timeline_views_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Timeline03()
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

