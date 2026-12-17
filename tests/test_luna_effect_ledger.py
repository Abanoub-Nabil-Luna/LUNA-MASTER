# -*- coding: utf-8 -*-
"""اختبارات سجل المآثر الخارجية — لا أثر يُطبق مرتين ولا حالة تُكتم."""
from __future__ import annotations

import json

import pytest

from modules.core.agents.luna_effect_ledger import (EffectLedger,
                                                    EffectLedgerError,
                                                    STATE_ATTEMPTED,
                                                    STATE_COMMITTED,
                                                    STATE_RESOLVED_UNAPPLIED)


def _ledger(tmp_path):
    return EffectLedger(tmp_path / 'effects.json')


def test_attempt_then_commit_roundtrip(tmp_path):
    ledger = _ledger(tmp_path)
    row = ledger.record_attempt('ext-abc', task_id='durable-1', step_id='durable-1-step-1')
    assert row['state'] == STATE_ATTEMPTED
    assert row['task_id'] == 'durable-1'
    committed = ledger.record_commit('ext-abc', result_text='written 3 files')
    assert committed['state'] == STATE_COMMITTED
    assert committed['result_digest']
    assert 'written 3 files' in committed['result_head']
    assert ledger.is_committed('ext-abc')
    assert ledger.unresolved() == []


def test_commit_after_attempt_is_enforced(tmp_path):
    ledger = _ledger(tmp_path)
    with pytest.raises(EffectLedgerError):
        ledger.record_commit('ext-abc', result_text='x')  # بلا attempt — خرق بروتوكول
    ledger.record_attempt('ext-abc', task_id='t', step_id='s')
    ledger.record_commit('ext-abc', result_text='x')
    # تكرار commit بنفس النتيجة لا يرفع خطأ (قِدَم حدث) — لكن نتيجة مختلفة تُرفض.
    ledger.record_commit('ext-abc', result_text='x')
    with pytest.raises(EffectLedgerError):
        ledger.record_commit('ext-abc', result_text='different')


def test_committed_effect_refuses_second_execution(tmp_path):
    ledger = _ledger(tmp_path)
    ledger.record_attempt('ext-abc', task_id='t1', step_id='s1')
    ledger.record_commit('ext-abc', result_text='applied')
    with pytest.raises(EffectLedgerError):
        ledger.record_attempt('ext-abc', task_id='t2', step_id='s2')


def test_unresolved_attempt_blocks_new_tasks_until_reconciliation(tmp_path):
    ledger = _ledger(tmp_path)
    ledger.record_attempt('ext-abc', task_id='t1', step_id='s1')
    # مهمة أخرى بنفس المفتاح: خطر تنفيذ مزدوج حقيقي — مرفوض.
    with pytest.raises(EffectLedgerError):
        ledger.record_attempt('ext-abc', task_id='t2', step_id='s2')
    pending = ledger.unresolved()
    assert len(pending) == 1 and pending[0]['task_id'] == 't1'


def test_same_task_step_reattempt_is_a_retry_not_a_duplicate(tmp_path):
    """إعادة محاولة نفس المهمة/الخطوة (retry أو مصالحة معلنة) مسموحة."""
    ledger = _ledger(tmp_path)
    ledger.record_attempt('ext-abc', task_id='t1', step_id='s1')
    row = ledger.record_attempt('ext-abc', task_id='t1', step_id='s1')
    assert row['state'] == STATE_ATTEMPTED


def test_resolve_applied_closes_effect_without_rerun(tmp_path):
    ledger = _ledger(tmp_path)
    ledger.record_attempt('ext-abc', task_id='t1', step_id='s1')
    row = ledger.resolve_applied('ext-abc', result_text='effect verified on disk',
                                 note='crash after apply')
    assert row['state'] == STATE_COMMITTED
    assert row['note'] == 'crash after apply'
    assert ledger.is_committed('ext-abc')
    assert ledger.unresolved() == []


def test_resolve_unapplied_allows_single_rerun(tmp_path):
    ledger = _ledger(tmp_path)
    ledger.record_attempt('ext-abc', task_id='t1', step_id='s1')
    row = ledger.resolve_unapplied('ext-abc', note='effect never reached disk')
    assert row['state'] == STATE_RESOLVED_UNAPPLIED
    rerun = ledger.record_attempt('ext-abc', task_id='t1', step_id='s1')
    assert rerun['state'] == STATE_ATTEMPTED
    assert rerun['reruns'] == 1
    ledger.record_commit('ext-abc', result_text='applied on rerun')
    assert ledger.is_committed('ext-abc')


def test_invalid_keys_and_inputs_are_rejected(tmp_path):
    ledger = _ledger(tmp_path)
    for bad_key in ('', ' ', 'has space', '../escape', 'x' * 201, None):
        with pytest.raises(EffectLedgerError):
            ledger.record_attempt(bad_key, task_id='t', step_id='s')
    ledger.record_attempt('ext-ok', task_id='t', step_id='s')
    with pytest.raises(EffectLedgerError):
        ledger.resolve_unapplied('ext-missing')
    with pytest.raises(EffectLedgerError):
        ledger.resolve_applied('ext-missing')
    with pytest.raises(EffectLedgerError):
        ledger.outcome('')


def test_unknown_key_outcome_is_none(tmp_path):
    ledger = _ledger(tmp_path)
    assert ledger.outcome('ext-nothing') is None
    assert ledger.is_committed('ext-nothing') is False


def test_corrupt_ledger_fails_closed(tmp_path):
    """سجل فاسد = رفض صريح — كتم الفساد يفتح باب التنفيذ المزدوج."""
    path = tmp_path / 'effects.json'
    path.write_text('{"schema_version": 1, "records": {', encoding='utf-8')
    ledger = EffectLedger(path)
    with pytest.raises(EffectLedgerError):
        ledger.outcome('ext-abc')
    with pytest.raises(EffectLedgerError):
        ledger.unresolved()


def test_foreign_schema_and_bad_records_fail_closed(tmp_path):
    path = tmp_path / 'effects.json'
    path.write_text(json.dumps({'schema_version': 99, 'records': {}}), encoding='utf-8')
    ledger = EffectLedger(path)
    with pytest.raises(EffectLedgerError):
        ledger.outcome('ext-abc')
    path.write_text(json.dumps({
        'schema_version': 1,
        'records': {'ext-abc': {'state': 'weird'}},
    }), encoding='utf-8')
    with pytest.raises(EffectLedgerError):
        ledger.unresolved()


def test_stats_and_persistence_roundtrip(tmp_path):
    path = tmp_path / 'effects.json'
    ledger = EffectLedger(path)
    ledger.record_attempt('ext-a', task_id='t', step_id='s1')
    ledger.record_attempt('ext-b', task_id='t', step_id='s2')
    ledger.record_commit('ext-a', result_text='ok')
    ledger.resolve_unapplied('ext-b', note='not applied')
    stats = ledger.stats()
    assert stats == {'records': 2, 'committed': 1, 'attempted': 0,
                     'resolved_unapplied': 1}
    # مثيل جديد على نفس الملف يرى الحالة نفسها — الاستمرارية عبر إعادة التشغيل.
    fresh = EffectLedger(path)
    assert fresh.is_committed('ext-a')
    assert fresh.outcome('ext-b')['state'] == STATE_RESOLVED_UNAPPLIED


def test_result_privacy_digest_only_long_results(tmp_path):
    ledger = _ledger(tmp_path)
    big_result = 'x' * 5000 + ' secret-token-xyz'
    ledger.record_attempt('ext-abc', task_id='t', step_id='s')
    row = ledger.record_commit('ext-abc', result_text=big_result)
    assert len(row['result_head']) <= 200
    assert row['result_digest'] != big_result[:32]


def test_record_limit_is_enforced(tmp_path):
    ledger = _ledger(tmp_path)
    with pytest.raises(EffectLedgerError):
        ledger.record_attempt('bad key with spaces', task_id='t', step_id='s')
