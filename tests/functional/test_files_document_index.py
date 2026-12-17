# -*- coding: utf-8 -*-
"""اختبارات مساحة files_document_index (فهرس المستندات) — مولّدة حتميًا بواسطة gen_functional.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest  # noqa: F401
from PySide6.QtCore import QObject

MOD = 'modules.functional.files_document_index.files_document_index_%03d'

from modules.functional.files_document_index.files_document_index_001 import Indexer01  # noqa: F401
from modules.functional.files_document_index.files_document_index_002 import Indexer02  # noqa: F401
from modules.functional.files_document_index.files_document_index_003 import Indexer03  # noqa: F401
from modules.functional.files_document_index.files_document_index_004 import Indexer04  # noqa: F401
from modules.functional.files_document_index.files_document_index_005 import Indexer05  # noqa: F401
from modules.functional.files_document_index.files_document_index_006 import Indexer06  # noqa: F401
from modules.functional.files_document_index.files_document_index_007 import Indexer07  # noqa: F401
from modules.functional.files_document_index.files_document_index_008 import Indexer08  # noqa: F401
from modules.functional.files_document_index.files_document_index_009 import Indexer09  # noqa: F401
from modules.functional.files_document_index.files_document_index_010 import Indexer10  # noqa: F401
from modules.functional.files_document_index.files_document_index_011 import Indexer11  # noqa: F401
from modules.functional.files_document_index.files_document_index_012 import Indexer12  # noqa: F401
from modules.functional.files_document_index.files_document_index_013 import Indexer13  # noqa: F401
from modules.functional.files_document_index.files_document_index_014 import Indexer14  # noqa: F401
from modules.functional.files_document_index.files_document_index_015 import Indexer15  # noqa: F401
from modules.functional.files_document_index.files_document_index_016 import Indexer16  # noqa: F401
from modules.functional.files_document_index.files_document_index_017 import Indexer17  # noqa: F401
from modules.functional.files_document_index.files_document_index_018 import Indexer18  # noqa: F401
from modules.functional.files_document_index.files_document_index_019 import Indexer19  # noqa: F401
from modules.functional.files_document_index.files_document_index_020 import Indexer20  # noqa: F401
from modules.functional.files_document_index.files_document_index_021 import Indexer21  # noqa: F401
from modules.functional.files_document_index.files_document_index_022 import Indexer22  # noqa: F401
from modules.functional.files_document_index.files_document_index_023 import Indexer23  # noqa: F401
from modules.functional.files_document_index.files_document_index_024 import Indexer24  # noqa: F401
from modules.functional.files_document_index.files_document_index_025 import Indexer25  # noqa: F401
from modules.functional.files_document_index.files_document_index_026 import Indexer26  # noqa: F401
from modules.functional.files_document_index.files_document_index_027 import Indexer27  # noqa: F401
from modules.functional.files_document_index.files_document_index_028 import Indexer28  # noqa: F401
from modules.functional.files_document_index.files_document_index_029 import Indexer29  # noqa: F401
from modules.functional.files_document_index.files_document_index_030 import Indexer30  # noqa: F401
from modules.functional.files_document_index.files_document_index_031 import Indexer31  # noqa: F401
from modules.functional.files_document_index.files_document_index_032 import Indexer32  # noqa: F401
from modules.functional.files_document_index.files_document_index_033 import Indexer33  # noqa: F401
from modules.functional.files_document_index.files_document_index_034 import Indexer34  # noqa: F401
from modules.functional.files_document_index.files_document_index_035 import Indexer35  # noqa: F401
from modules.functional.files_document_index.files_document_index_036 import Indexer36  # noqa: F401
from modules.functional.files_document_index.files_document_index_001 import SCAN_STATES, clamp, stable_key, chunk_text, normalize_ar, format_count_ar


def test_area_files_document_index_imports_all_modules():
    """كل موديولات المساحة تستورد وفيها الجداول."""
    for i in range(1, 37):
        mod = __import__(MOD % i, fromlist=['x'])
        assert hasattr(mod, 'AR_LABELS')
        assert mod.AR_LABELS
        assert hasattr(mod, 'TABLE') and mod.TABLE

def test_area_files_document_index_state_machine():
    """آلة الحالة تقبل القانوني وترفض غيره."""
    mod = __import__(MOD % 1, fromlist=['x'])
    states = SCAN_STATES
    obj = mod.Indexer01()
    assert obj.set_state(1) is True
    assert obj.state == 1
    assert obj.set_state(99) is False
    assert obj.state == 1
    for s in range(len(states)):
        o = mod.Indexer01()
        for nxt in mod.VALID_TRANSITIONS[s]:
            o.state = s
            assert o.set_state(nxt) is True

def test_area_files_document_index_helpers_deterministic():
    """المساعدات الحتمية مستقرة."""
    assert clamp(5, 0, 3) == 3
    assert clamp(-2, 0, 3) == 0
    assert stable_key('abc') == stable_key('abc')
    assert stable_key('abc') != stable_key('abd')
    assert len(chunk_text('x' * 1000, 300)) == 4
    assert normalize_ar('أحمد') == normalize_ar('اَحْمَد')
    assert format_count_ar(0) == 'لا وحدة'
    assert format_count_ar(1) == 'وحدة واحدة'

def test_area_files_document_index_registry_builds():
    """السجل الافتراضي يبنى من موديولات مختارة."""
    for i in (1, 18, 36):
        mod = __import__(MOD % i, fromlist=['x'])
        reg = mod.build_default_registry()
        assert set(reg.keys()) == {'main', 'aux', 'panel'}
        assert reg['main'] is not None and reg['aux'] is not None

def test_area_files_document_index_roundtrip():
    """لقطة وإعادة بناء — حتمية."""
    mod = __import__(MOD % 2, fromlist=['x'])
    obj = mod.Indexer02()
    snap = obj.to_dict()
    obj2 = mod.Indexer02.from_dict(snap)
    assert obj2.to_dict() == snap

def test_area_files_document_index_methods_deterministic():
    """مناهج الفئة الرئيسية حتمية: استدعاء متكرر = نفس النتيجة."""
    mod = __import__(MOD % 3, fromlist=['x'])
    obj = mod.Indexer03()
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

