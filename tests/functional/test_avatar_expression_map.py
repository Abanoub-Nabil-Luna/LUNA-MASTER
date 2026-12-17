# -*- coding: utf-8 -*-
"""اختبارات مساحة avatar_expression_map (خريطة تعبيرات الأفاتار) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.avatar_expression_map.avatar_expression_map_%03d'

from modules.functional.avatar_expression_map.avatar_expression_map_001 import Expression01  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_002 import Expression02  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_003 import Expression03  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_004 import Expression04  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_005 import Expression05  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_006 import Expression06  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_007 import Expression07  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_008 import Expression08  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_009 import Expression09  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_010 import Expression10  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_011 import Expression11  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_012 import Expression12  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_013 import Expression13  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_014 import Expression14  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_015 import Expression15  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_016 import Expression16  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_017 import Expression17  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_018 import Expression18  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_019 import Expression19  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_020 import Expression20  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_021 import Expression21  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_022 import Expression22  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_023 import Expression23  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_024 import Expression24  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_025 import Expression25  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_026 import Expression26  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_027 import Expression27  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_028 import Expression28  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_029 import Expression29  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_030 import Expression30  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_031 import Expression31  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_032 import Expression32  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_033 import Expression33  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_034 import Expression34  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_035 import Expression35  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_036 import Expression36  # noqa: F401
from modules.functional.avatar_expression_map.avatar_expression_map_001 import MODEL_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_avatar_expression_map_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_avatar_expression_map_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = MODEL_STATES
    obj = mod.Expression01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Expression01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_avatar_expression_map_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_avatar_expression_map_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_avatar_expression_map_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Expression02()
    snap = obj.to_dict()
    obj2 = mod.Expression02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_avatar_expression_map_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Expression03()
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

