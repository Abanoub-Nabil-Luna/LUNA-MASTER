# -*- coding: utf-8 -*-
"""اختبارات مساحة files_scan_progress (تقدم فحص الملفات) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.files_scan_progress.files_scan_progress_%03d'

from modules.functional.files_scan_progress.files_scan_progress_001 import Scanner01  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_002 import Scanner02  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_003 import Scanner03  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_004 import Scanner04  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_005 import Scanner05  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_006 import Scanner06  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_007 import Scanner07  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_008 import Scanner08  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_009 import Scanner09  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_010 import Scanner10  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_011 import Scanner11  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_012 import Scanner12  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_013 import Scanner13  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_014 import Scanner14  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_015 import Scanner15  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_016 import Scanner16  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_017 import Scanner17  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_018 import Scanner18  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_019 import Scanner19  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_020 import Scanner20  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_021 import Scanner21  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_022 import Scanner22  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_023 import Scanner23  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_024 import Scanner24  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_025 import Scanner25  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_026 import Scanner26  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_027 import Scanner27  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_028 import Scanner28  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_029 import Scanner29  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_030 import Scanner30  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_031 import Scanner31  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_032 import Scanner32  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_033 import Scanner33  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_034 import Scanner34  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_035 import Scanner35  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_036 import Scanner36  # noqa: F401
from modules.functional.files_scan_progress.files_scan_progress_001 import SCAN_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_files_scan_progress_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_files_scan_progress_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = SCAN_STATES
    obj = mod.Scanner01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Scanner01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_files_scan_progress_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_files_scan_progress_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_files_scan_progress_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Scanner02()
    snap = obj.to_dict()
    obj2 = mod.Scanner02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_files_scan_progress_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Scanner03()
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

