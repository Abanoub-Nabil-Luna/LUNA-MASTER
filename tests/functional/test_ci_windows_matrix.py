# -*- coding: utf-8 -*-
"""اختبارات مساحة ci_windows_matrix (مصفوفة ويندوز للاختبارات) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.ci_windows_matrix.ci_windows_matrix_%03d'

from modules.functional.ci_windows_matrix.ci_windows_matrix_001 import Matrix01  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_002 import Matrix02  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_003 import Matrix03  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_004 import Matrix04  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_005 import Matrix05  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_006 import Matrix06  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_007 import Matrix07  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_008 import Matrix08  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_009 import Matrix09  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_010 import Matrix10  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_011 import Matrix11  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_012 import Matrix12  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_013 import Matrix13  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_014 import Matrix14  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_015 import Matrix15  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_016 import Matrix16  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_017 import Matrix17  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_018 import Matrix18  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_019 import Matrix19  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_020 import Matrix20  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_021 import Matrix21  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_022 import Matrix22  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_023 import Matrix23  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_024 import Matrix24  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_025 import Matrix25  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_026 import Matrix26  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_027 import Matrix27  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_028 import Matrix28  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_029 import Matrix29  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_030 import Matrix30  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_031 import Matrix31  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_032 import Matrix32  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_033 import Matrix33  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_034 import Matrix34  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_035 import Matrix35  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_036 import Matrix36  # noqa: F401
from modules.functional.ci_windows_matrix.ci_windows_matrix_001 import GATE_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_ci_windows_matrix_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_ci_windows_matrix_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = GATE_STATES
    obj = mod.Matrix01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Matrix01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_ci_windows_matrix_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_ci_windows_matrix_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_ci_windows_matrix_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Matrix02()
    snap = obj.to_dict()
    obj2 = mod.Matrix02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_ci_windows_matrix_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Matrix03()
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

