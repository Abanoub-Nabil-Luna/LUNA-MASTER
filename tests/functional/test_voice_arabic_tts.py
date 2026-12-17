# -*- coding: utf-8 -*-
"""اختبارات مساحة voice_arabic_tts (الصوت العربي TTS) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.voice_arabic_tts.voice_arabic_tts_%03d'

from modules.functional.voice_arabic_tts.voice_arabic_tts_001 import Tts01  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_002 import Tts02  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_003 import Tts03  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_004 import Tts04  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_005 import Tts05  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_006 import Tts06  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_007 import Tts07  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_008 import Tts08  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_009 import Tts09  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_010 import Tts10  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_011 import Tts11  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_012 import Tts12  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_013 import Tts13  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_014 import Tts14  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_015 import Tts15  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_016 import Tts16  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_017 import Tts17  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_018 import Tts18  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_019 import Tts19  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_020 import Tts20  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_021 import Tts21  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_022 import Tts22  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_023 import Tts23  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_024 import Tts24  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_025 import Tts25  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_026 import Tts26  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_027 import Tts27  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_028 import Tts28  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_029 import Tts29  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_030 import Tts30  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_031 import Tts31  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_032 import Tts32  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_033 import Tts33  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_034 import Tts34  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_035 import Tts35  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_036 import Tts36  # noqa: F401
from modules.functional.voice_arabic_tts.voice_arabic_tts_001 import VOICE_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_voice_arabic_tts_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_voice_arabic_tts_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = VOICE_STATES
    obj = mod.Tts01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Tts01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_voice_arabic_tts_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_voice_arabic_tts_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_voice_arabic_tts_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Tts02()
    snap = obj.to_dict()
    obj2 = mod.Tts02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_voice_arabic_tts_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Tts03()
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

