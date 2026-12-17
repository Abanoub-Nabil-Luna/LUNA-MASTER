# -*- coding: utf-8 -*-
"""اختبارات مساحة security_scan_policies (سياسات الفحص الأمني) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.security_scan_policies.security_scan_policies_%03d'

from modules.functional.security_scan_policies.security_scan_policies_001 import Policy01  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_002 import Policy02  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_003 import Policy03  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_004 import Policy04  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_005 import Policy05  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_006 import Policy06  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_007 import Policy07  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_008 import Policy08  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_009 import Policy09  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_010 import Policy10  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_011 import Policy11  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_012 import Policy12  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_013 import Policy13  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_014 import Policy14  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_015 import Policy15  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_016 import Policy16  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_017 import Policy17  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_018 import Policy18  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_019 import Policy19  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_020 import Policy20  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_021 import Policy21  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_022 import Policy22  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_023 import Policy23  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_024 import Policy24  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_025 import Policy25  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_026 import Policy26  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_027 import Policy27  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_028 import Policy28  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_029 import Policy29  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_030 import Policy30  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_031 import Policy31  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_032 import Policy32  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_033 import Policy33  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_034 import Policy34  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_035 import Policy35  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_036 import Policy36  # noqa: F401
from modules.functional.security_scan_policies.security_scan_policies_001 import POLICY_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_security_scan_policies_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_security_scan_policies_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = POLICY_STATES
    obj = mod.Policy01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Policy01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_security_scan_policies_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_security_scan_policies_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_security_scan_policies_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Policy02()
    snap = obj.to_dict()
    obj2 = mod.Policy02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_security_scan_policies_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Policy03()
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

