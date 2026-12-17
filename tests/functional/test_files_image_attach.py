# -*- coding: utf-8 -*-
"""اختبارات مساحة files_image_attach (مرفقات الصور) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.files_image_attach.files_image_attach_%03d'

from modules.functional.files_image_attach.files_image_attach_001 import Image01  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_002 import Image02  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_003 import Image03  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_004 import Image04  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_005 import Image05  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_006 import Image06  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_007 import Image07  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_008 import Image08  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_009 import Image09  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_010 import Image10  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_011 import Image11  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_012 import Image12  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_013 import Image13  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_014 import Image14  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_015 import Image15  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_016 import Image16  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_017 import Image17  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_018 import Image18  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_019 import Image19  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_020 import Image20  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_021 import Image21  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_022 import Image22  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_023 import Image23  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_024 import Image24  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_025 import Image25  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_026 import Image26  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_027 import Image27  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_028 import Image28  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_029 import Image29  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_030 import Image30  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_031 import Image31  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_032 import Image32  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_033 import Image33  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_034 import Image34  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_035 import Image35  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_036 import Image36  # noqa: F401
from modules.functional.files_image_attach.files_image_attach_001 import SCAN_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_files_image_attach_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_files_image_attach_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = SCAN_STATES
    obj = mod.Image01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Image01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_files_image_attach_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_files_image_attach_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_files_image_attach_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Image02()
    snap = obj.to_dict()
    obj2 = mod.Image02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_files_image_attach_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Image03()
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

