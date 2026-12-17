# -*- coding: utf-8 -*-
"""اختبارات مساحة voice_lipsync_frames (مزامنة الشفاه) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.voice_lipsync_frames.voice_lipsync_frames_%03d'

from modules.functional.voice_lipsync_frames.voice_lipsync_frames_001 import Lipsync01  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_002 import Lipsync02  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_003 import Lipsync03  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_004 import Lipsync04  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_005 import Lipsync05  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_006 import Lipsync06  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_007 import Lipsync07  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_008 import Lipsync08  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_009 import Lipsync09  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_010 import Lipsync10  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_011 import Lipsync11  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_012 import Lipsync12  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_013 import Lipsync13  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_014 import Lipsync14  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_015 import Lipsync15  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_016 import Lipsync16  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_017 import Lipsync17  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_018 import Lipsync18  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_019 import Lipsync19  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_020 import Lipsync20  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_021 import Lipsync21  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_022 import Lipsync22  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_023 import Lipsync23  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_024 import Lipsync24  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_025 import Lipsync25  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_026 import Lipsync26  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_027 import Lipsync27  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_028 import Lipsync28  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_029 import Lipsync29  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_030 import Lipsync30  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_031 import Lipsync31  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_032 import Lipsync32  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_033 import Lipsync33  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_034 import Lipsync34  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_035 import Lipsync35  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_036 import Lipsync36  # noqa: F401
from modules.functional.voice_lipsync_frames.voice_lipsync_frames_001 import VOICE_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_voice_lipsync_frames_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_voice_lipsync_frames_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = VOICE_STATES
    obj = mod.Lipsync01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Lipsync01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_voice_lipsync_frames_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_voice_lipsync_frames_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_voice_lipsync_frames_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Lipsync02()
    snap = obj.to_dict()
    obj2 = mod.Lipsync02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_voice_lipsync_frames_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Lipsync03()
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

