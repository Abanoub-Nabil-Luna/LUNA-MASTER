# -*- coding: utf-8 -*-
"""اختبارات مساحة voice_wake_word (كلمة الاستيقاظ) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.voice_wake_word.voice_wake_word_%03d'

from modules.functional.voice_wake_word.voice_wake_word_001 import Wake01  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_002 import Wake02  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_003 import Wake03  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_004 import Wake04  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_005 import Wake05  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_006 import Wake06  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_007 import Wake07  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_008 import Wake08  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_009 import Wake09  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_010 import Wake10  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_011 import Wake11  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_012 import Wake12  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_013 import Wake13  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_014 import Wake14  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_015 import Wake15  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_016 import Wake16  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_017 import Wake17  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_018 import Wake18  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_019 import Wake19  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_020 import Wake20  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_021 import Wake21  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_022 import Wake22  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_023 import Wake23  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_024 import Wake24  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_025 import Wake25  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_026 import Wake26  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_027 import Wake27  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_028 import Wake28  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_029 import Wake29  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_030 import Wake30  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_031 import Wake31  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_032 import Wake32  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_033 import Wake33  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_034 import Wake34  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_035 import Wake35  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_036 import Wake36  # noqa: F401
from modules.functional.voice_wake_word.voice_wake_word_001 import VOICE_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_voice_wake_word_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_voice_wake_word_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = VOICE_STATES
    obj = mod.Wake01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Wake01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_voice_wake_word_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_voice_wake_word_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_voice_wake_word_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Wake02()
    snap = obj.to_dict()
    obj2 = mod.Wake02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_voice_wake_word_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Wake03()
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

