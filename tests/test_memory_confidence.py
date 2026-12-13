# -*- coding: utf-8 -*-
"""اختبارات درجات الثقة في الذاكرة الموحدة (بند 9: درجة ثقة لكل معلومة)."""
from __future__ import annotations

import json

from modules.core.memory.loky_memory_plus import SemanticMemory
from modules.core.memory.loky_memory_factory import SemanticAdapter


def test_confidence_base_follows_source(tmp_path):
    memory = SemanticMemory(tmp_path)
    user_item = memory.add('بشتغل مهندس برمجيات', kind='user', source='user')['item']
    chat_item = memory.add('بحب القهوة سادة', kind='episodic', source='chat')['item']
    correction_item = memory.learn_from_correction('عندي 20 سنة', 'عندي 25 سنة')['item']
    assert user_item['confidence'] == 0.7
    assert chat_item['confidence'] == 0.5
    assert correction_item['confidence'] == 0.9


def test_confirmed_repetition_reinforces_confidence_up_to_cap(tmp_path):
    memory = SemanticMemory(tmp_path)
    first = memory.add('اسمي أدهم', kind='user', source='user')['item']
    assert first['confidence'] == 0.7
    second = memory.add('اسمي أدهم', kind='user', source='user')
    assert second['action'] in ('duplicate', 'merged')
    assert second['item']['confidence'] == 0.75
    for _ in range(10):
        memory.add('اسمي أدهم', kind='user', source='user')
    assert memory.search('أدهم')[0]['confidence'] <= 0.95


def test_correction_lowers_wrong_item_and_links_superseder(tmp_path):
    memory = SemanticMemory(tmp_path)
    wrong = memory.add('بخطط لمشروع الترجمة الأدبية مساء كل يوم', kind='episodic', source='chat')['item']
    assert wrong['confidence'] == 0.5
    res = memory.learn_from_correction(
        'بخطط لمشروع الترجمة الأدبية مساء كل يوم',
        'مشروع الترجمة الأدبية اتلغى خالص')
    assert res['item']['kind'] == 'procedural'
    reloaded = SemanticMemory(tmp_path)
    rows = {row['text']: row for row in reloaded.list_items()}
    assert rows['بخطط لمشروع الترجمة الأدبية مساء كل يوم']['confidence'] == 0.2
    assert rows['بخطط لمشروع الترجمة الأدبية مساء كل يوم']['history'][-1]['corrected_by'] == res['item']['id']


def test_slot_replacement_by_correction_gets_correction_confidence(tmp_path):
    memory = SemanticMemory(tmp_path)
    wrong = memory.add('أنا ساكن في الإسكندرية', kind='user', source='user')['item']
    res = memory.learn_from_correction('أنا ساكن في الإسكندرية', 'أنا ساكن في القاهرة')
    assert res['action'] == 'replaced'
    reloaded = SemanticMemory(tmp_path)
    rows = {row['id']: row for row in reloaded.list_items()}
    assert rows[wrong['id']]['confidence'] == 0.9
    assert rows[wrong['id']]['history'][-1]['text'] == 'أنا ساكن في الإسكندرية'


def test_legacy_items_without_confidence_backfill_by_source(tmp_path):
    legacy = [{
        'id': 'legacy000001', 'text': 'اسمي سارة', 'kind': 'user',
        'project': 'personal', 'source': 'user', 'created': '2026-01-01T00:00:00',
        'updated': '2026-01-01T00:00:00', 'hits': 0,
    }]
    store = tmp_path / 'lok_data' / 'semantic_memory.json'
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(json.dumps(legacy, ensure_ascii=False), encoding='utf-8')
    memory = SemanticMemory(tmp_path)
    rows = memory.list_items()
    assert rows[0]['confidence'] == 0.7
    assert memory.search('سارة')[0]['confidence'] == 0.7


def test_stats_report_confidence_average_and_low_confidence(tmp_path):
    memory = SemanticMemory(tmp_path)
    memory.add('معلومة واثقين منها', kind='semantic', source='user')
    memory.add('معلومة مرجوبة', kind='semantic', source='chat')
    stats = memory.stats()
    assert stats['total'] == 2
    assert 0 <= stats['confidence_avg_pct'] <= 100
    assert stats['low_confidence'] == 0


def test_external_engine_results_declare_unknown_confidence(tmp_path):
    class _Engine:
        def add(self, texts, metas=None):
            return len(texts)

        def search(self, query, k=5):
            return [{'text': 'نتيجة خارجية', 'meta': {'kind': 'semantic'}}] * 1

        def close(self):
            return None

    adapter = SemanticAdapter(_Engine(), label='external-test')
    hits = adapter.search('نتيجة')
    assert hits[0]['confidence'] is None
