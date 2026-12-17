# -*- coding: utf-8 -*-
"""اختبارات مساحة core_config_schema (مخطط الإعدادات) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.core_config_schema.core_config_schema_%03d'

from modules.functional.core_config_schema.core_config_schema_001 import Schema01  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_002 import Schema02  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_003 import Schema03  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_004 import Schema04  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_005 import Schema05  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_006 import Schema06  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_007 import Schema07  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_008 import Schema08  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_009 import Schema09  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_010 import Schema10  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_011 import Schema11  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_012 import Schema12  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_013 import Schema13  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_014 import Schema14  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_015 import Schema15  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_016 import Schema16  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_017 import Schema17  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_018 import Schema18  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_019 import Schema19  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_020 import Schema20  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_021 import Schema21  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_022 import Schema22  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_023 import Schema23  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_024 import Schema24  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_025 import Schema25  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_026 import Schema26  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_027 import Schema27  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_028 import Schema28  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_029 import Schema29  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_030 import Schema30  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_031 import Schema31  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_032 import Schema32  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_033 import Schema33  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_034 import Schema34  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_035 import Schema35  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_036 import Schema36  # noqa: F401
from modules.functional.core_config_schema.core_config_schema_001 import BUS_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_core_config_schema_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_core_config_schema_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = BUS_STATES
    obj = mod.Schema01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Schema01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_core_config_schema_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_core_config_schema_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_core_config_schema_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Schema02()
    snap = obj.to_dict()
    obj2 = mod.Schema02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_core_config_schema_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Schema03()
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

