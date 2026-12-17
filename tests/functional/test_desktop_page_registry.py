# -*- coding: utf-8 -*-
"""اختبارات مساحة desktop_page_registry (سجل صفحات الديسكتوب) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.desktop_page_registry.desktop_page_registry_%03d'

from modules.functional.desktop_page_registry.desktop_page_registry_001 import Registry01  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_002 import Registry02  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_003 import Registry03  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_004 import Registry04  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_005 import Registry05  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_006 import Registry06  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_007 import Registry07  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_008 import Registry08  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_009 import Registry09  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_010 import Registry10  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_011 import Registry11  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_012 import Registry12  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_013 import Registry13  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_014 import Registry14  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_015 import Registry15  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_016 import Registry16  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_017 import Registry17  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_018 import Registry18  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_019 import Registry19  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_020 import Registry20  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_021 import Registry21  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_022 import Registry22  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_023 import Registry23  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_024 import Registry24  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_025 import Registry25  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_026 import Registry26  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_027 import Registry27  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_028 import Registry28  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_029 import Registry29  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_030 import Registry30  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_031 import Registry31  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_032 import Registry32  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_033 import Registry33  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_034 import Registry34  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_035 import Registry35  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_036 import Registry36  # noqa: F401
from modules.functional.desktop_page_registry.desktop_page_registry_001 import WINDOW_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_desktop_page_registry_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_desktop_page_registry_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = WINDOW_STATES
    obj = mod.Registry01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Registry01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_desktop_page_registry_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_desktop_page_registry_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_desktop_page_registry_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Registry02()
    snap = obj.to_dict()
    obj2 = mod.Registry02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_desktop_page_registry_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Registry03()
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

