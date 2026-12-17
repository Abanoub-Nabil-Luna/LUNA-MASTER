# -*- coding: utf-8 -*-
"""اختبارات مساحة desktop_launch_matrix (مصفوفة تشغيل الديسكتوب) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.desktop_launch_matrix.desktop_launch_matrix_%03d'

from modules.functional.desktop_launch_matrix.desktop_launch_matrix_001 import Launcher01  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_002 import Launcher02  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_003 import Launcher03  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_004 import Launcher04  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_005 import Launcher05  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_006 import Launcher06  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_007 import Launcher07  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_008 import Launcher08  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_009 import Launcher09  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_010 import Launcher10  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_011 import Launcher11  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_012 import Launcher12  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_013 import Launcher13  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_014 import Launcher14  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_015 import Launcher15  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_016 import Launcher16  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_017 import Launcher17  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_018 import Launcher18  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_019 import Launcher19  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_020 import Launcher20  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_021 import Launcher21  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_022 import Launcher22  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_023 import Launcher23  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_024 import Launcher24  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_025 import Launcher25  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_026 import Launcher26  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_027 import Launcher27  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_028 import Launcher28  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_029 import Launcher29  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_030 import Launcher30  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_031 import Launcher31  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_032 import Launcher32  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_033 import Launcher33  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_034 import Launcher34  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_035 import Launcher35  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_036 import Launcher36  # noqa: F401
from modules.functional.desktop_launch_matrix.desktop_launch_matrix_001 import WINDOW_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_desktop_launch_matrix_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_desktop_launch_matrix_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = WINDOW_STATES
    obj = mod.Launcher01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Launcher01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_desktop_launch_matrix_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_desktop_launch_matrix_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_desktop_launch_matrix_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Launcher02()
    snap = obj.to_dict()
    obj2 = mod.Launcher02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_desktop_launch_matrix_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Launcher03()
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

