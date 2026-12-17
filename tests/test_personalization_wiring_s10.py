# -*- coding: utf-8 -*-
"""اختبارات ربط الملف الشخصي بالذاكرة المشروعة (النظام 10 — evolution_personalization).

المكوّن الناقص الموثق في سجل التدقيق: «ربط الملف الشخصي بالذاكرة المشروعة
بالمستخدم فقط». هذه الاختبارات تثبت:
1) PersonaMemoryLink يكتب في الذاكرة بقائمة بيضاء: أربع قيم معروفة 0-100 فقط —
   أي مفتاح آخر في الحالة (حتى لو بدأ شكله بيانات حساسة) لا يُكتب أبدًا.
2) بلا ذاكرة: حالة unbound صريحة بلا استثناءات؛ ذاكرة تفشل: حالة error بلا انهيار.
3) دورة كاملة مع SemanticMemory الحقيقية: مزامنة ثم استعادة القيم.
4) ExtraHub.bind_semantic_memory يربط الملف الشخصي تلقائيًا في نفس لحظة ربط
   التصحيحات — بلا أي تغيير في main.py — وpersona_profile_stats يعرض الحالة،
   وعقد التصحيحات القائم يبقى كما هو تمامًا.

الاختبارات مكتوبة ولم تُشغَّل آليًا (بيئة الجلسة لا تنفذ كود المشروع) —
أمر التشغيل على Windows بعد الدمج:
    python -m pytest tests/test_personalization_wiring_s10.py -v
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from modules.core.ui_support import loky_persona
from modules.core.ui_support.loky_persona import PersonaMemoryLink, memory_link


class _FakeMemory:
    def __init__(self, fail: bool = False):
        self.added = []
        self._fail = fail

    def add(self, text, kind='semantic', project='personal', source='user'):
        if self._fail:
            raise RuntimeError('boom')
        self.added.append({'text': text, 'kind': kind, 'source': source})
        return {'action': 'added', 'item': {'id': 'x1', 'text': text}}


@pytest.fixture(autouse=True)
def _reset_link_singleton():
    loky_persona._MEMORY_LINK = None
    yield
    loky_persona._MEMORY_LINK = None


STATE = {'persona': {'humor': 120, 'bluntness': -5, 'detail': 50, 'formality': 30},
         'api_key': 'sk-should-never-be-written'}


def test_sync_writes_only_whitelisted_clamped_values():
    memory = _FakeMemory()
    link = PersonaMemoryLink()
    link.bind(memory)
    result = link.sync_profile_to_memory(STATE)
    assert result['status'] == 'ok' and result['action'] == 'added'
    assert result['values'] == {'humor': 100, 'bluntness': 0, 'detail': 50, 'formality': 30}
    assert len(memory.added) == 1
    written = memory.added[0]
    assert written['source'] == 'persona_profile'
    assert written['kind'] == 'user'
    assert 'المرح=100' in written['text'] and 'الصراحة=0' in written['text']
    assert 'sk-should-never-be-written' not in written['text']


def test_unbound_and_error_statuses():
    link = PersonaMemoryLink()
    assert link.sync_profile_to_memory(STATE)['status'] == 'unbound'
    assert link.profile_from_memory()['status'] == 'unbound'
    link.bind(_FakeMemory(fail=True))
    outcome = link.sync_profile_to_memory(STATE)
    assert outcome['status'] == 'error' and outcome['error'] == 'RuntimeError'


def test_real_memory_roundtrip(tmp_path):
    from modules.core.memory.loky_memory_plus import SemanticMemory

    link = PersonaMemoryLink()
    link.bind(SemanticMemory(tmp_path))
    assert link.sync_profile_to_memory(STATE)['status'] == 'ok'
    restored = link.profile_from_memory()
    assert restored['status'] == 'ok'
    assert restored['values'] == {'humor': 100, 'bluntness': 0, 'detail': 50, 'formality': 30}


def test_missing_profile_status_on_empty_memory(tmp_path):
    from modules.core.memory.loky_memory_plus import SemanticMemory

    link = PersonaMemoryLink()
    link.bind(SemanticMemory(tmp_path))
    assert link.profile_from_memory()['status'] == 'missing'


def test_hub_binds_persona_automatically(tmp_path):
    from modules.core.features.loky_extra_hub import ExtraHubServices

    hub = ExtraHubServices(tmp_path)
    memory = _FakeMemory()
    hub.bind_semantic_memory(memory)
    assert hub.persona_profile_stats()['memory_bound'] is True
    assert memory_link().memory_bound is True
    # عقد التصحيحات القائم يبقى كما هو تمامًا
    assert hub.correction_stats()['memory_bound'] is True


def test_hub_unbind_keeps_states_consistent(tmp_path):
    from modules.core.features.loky_extra_hub import ExtraHubServices

    hub = ExtraHubServices(tmp_path)
    hub.bind_semantic_memory(None)
    assert hub.persona_profile_stats()['memory_bound'] is False
    assert hub.correction_stats()['memory_bound'] is False
