# -*- coding: utf-8 -*-
"""اختبارات مساحة study_attachment_quiz (اختبارات المرفقات) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.study_attachment_quiz.study_attachment_quiz_%03d'

from modules.functional.study_attachment_quiz.study_attachment_quiz_001 import Quiz01  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_002 import Quiz02  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_003 import Quiz03  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_004 import Quiz04  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_005 import Quiz05  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_006 import Quiz06  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_007 import Quiz07  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_008 import Quiz08  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_009 import Quiz09  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_010 import Quiz10  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_011 import Quiz11  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_012 import Quiz12  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_013 import Quiz13  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_014 import Quiz14  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_015 import Quiz15  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_016 import Quiz16  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_017 import Quiz17  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_018 import Quiz18  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_019 import Quiz19  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_020 import Quiz20  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_021 import Quiz21  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_022 import Quiz22  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_023 import Quiz23  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_024 import Quiz24  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_025 import Quiz25  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_026 import Quiz26  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_027 import Quiz27  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_028 import Quiz28  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_029 import Quiz29  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_030 import Quiz30  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_031 import Quiz31  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_032 import Quiz32  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_033 import Quiz33  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_034 import Quiz34  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_035 import Quiz35  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_036 import Quiz36  # noqa: F401
from modules.functional.study_attachment_quiz.study_attachment_quiz_001 import SESSION_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_study_attachment_quiz_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_study_attachment_quiz_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = SESSION_STATES
    obj = mod.Quiz01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Quiz01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_study_attachment_quiz_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_study_attachment_quiz_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_study_attachment_quiz_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Quiz02()
    snap = obj.to_dict()
    obj2 = mod.Quiz02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_study_attachment_quiz_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Quiz03()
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

