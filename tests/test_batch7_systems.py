# -*- coding: utf-8 -*-
"""دفعة 7 — eval جودة التخطيط، مرشحو الأرشفة بقرارات، أدوات إحصاء في السجل، محاكي في الـHub."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "modules" / "core"))

from loky_cognition import ThinkingEngine, plan_quality_metrics  # noqa: E402
from loky_archive_index import ArchiveIndex  # noqa: E402
from loky_extra_hub import ExtraHubServices  # noqa: E402


class _ScriptedLLM:
    def __init__(self, replies):
        self.replies = list(replies)
        self.n = 0

    def __call__(self, messages, task='reasoning', **kwargs):
        self.n += 1
        return self.replies.pop(0) if self.replies else ''


def _plan(steps):
    return json.dumps({'steps': [{'title': t, 'goal': g} for t, g in steps]}, ensure_ascii=False)


# ------------------------------------------------ eval جودة التخطيط (cognitive_core)
def _multi_step_result(plan_steps, step_scores):
    replies = [_plan(plan_steps)]
    for answer, score in step_scores:
        replies.append(f'{answer}\nالإجابة النهائية: {answer}')
        replies.append(json.dumps({'score': score}, ensure_ascii=False))
    replies.append('الإجابة النهائية: تجميع')
    return ThinkingEngine(_ScriptedLLM(replies), samples=1).think_multi_step('مهمة تقويم')


def test_eval_metrics_detect_duplicate_steps_and_low_confidence():
    result = _multi_step_result(
        [('بحث', 'ادور'), ('بحث', 'ادور تاني'), ('تلخيص', 'لخص')],
        [('أ', 80), ('ب', 40), ('ج', 70)])
    m = plan_quality_metrics(result)
    assert m['is_multi_step'] and m['steps'] == 3
    assert m['duplicate_steps'] == 1
    assert m['low_confidence_steps'] == 1
    assert m['confidence_spread'] == 40
    assert m['degradation'] == 10


def test_eval_metrics_on_plain_think_path_report_not_measurable():
    llm = _ScriptedLLM(['إجابة مباشرة'])
    result = ThinkingEngine(llm, samples=1).think_multi_step('سؤال بسيط')
    m = plan_quality_metrics(result)
    assert m['is_multi_step'] is False and m['steps'] == 0


def test_eval_metrics_agree_with_engine_confidence():
    result = _multi_step_result([('واحدة', 'أ'), ('اثنين', 'ب')], [('أ', 90), ('ب', 80)])
    m = plan_quality_metrics(result)
    assert m['avg_confidence'] == 85
    assert result.confidence == 85
    assert m['issues_count'] == 0


# ---------------------------------------- مرشحو الأرشفة وقراراتهم (digital_archive)
def _make_index(tmp_path):
    from loky_archive_index import ArchiveIndex as _AI
    return _AI(tmp_path / 'archive.sqlite3', allowed_roots=[tmp_path])


def _age_indexed_at(database_path, path, age_days):
    import sqlite3
    from datetime import datetime, timedelta, timezone
    old = (datetime.now(timezone.utc) - timedelta(days=age_days)).isoformat()
    con = sqlite3.connect(database_path)
    con.execute("UPDATE archive_items SET indexed_at = ? WHERE path = ?",
                (old, str(path.resolve())))
    con.commit()
    con.close()


def _indexed(tmp_path, name, idx, age_days=30):
    f = tmp_path / name
    f.write_text('x' * 10, encoding='utf-8')
    idx.index_file(f, tags=['تقارير'])
    _age_indexed_at(tmp_path / 'archive.sqlite3', f, age_days)
    return f


def test_retention_decision_flow_records_and_filters_pending(tmp_path):
    idx = _make_index(tmp_path)
    f_old = _indexed(tmp_path, 'قديم.txt', idx, age_days=90)
    _indexed(tmp_path, 'جديد.txt', idx, age_days=1)
    assert [c['name'] for c in idx.pending_retention_candidates(older_than_days=30)] == ['قديم.txt']

    res = idx.record_retention_decision(f_old, 'archive', note='نُقل للأرشيف')
    assert res['status'] == 'ok' and res['persisted']
    assert idx.pending_retention_candidates(older_than_days=30) == []
    assert idx.retention_history(f_old)[-1]['decision'] == 'archive'

    reloaded = _make_index(tmp_path)
    assert reloaded.retention_history(f_old)[-1]['decision'] == 'archive'


def test_retention_decisions_are_validated_and_never_execute_deletion(tmp_path):
    idx = _make_index(tmp_path)
    f = _indexed(tmp_path, 'ملف.txt', idx, age_days=90)
    assert idx.record_retention_decision(f, 'delete_now')['status'] == 'error_invalid_decision'
    res = idx.record_retention_decision(f, 'delete_approved')
    assert res['status'] == 'ok'
    assert f.exists()
    assert idx.record_retention_decision(tmp_path / 'مش-مفهرس.txt', 'keep')['status'] == 'error_not_indexed'


# ------------------------------ أدوات الإحصاء في سجل القدرات (data_science runtime)
def test_data_analysis_tool_specs_include_new_statistics(tmp_path, monkeypatch):
    from luna_capability_runtime import CapabilityRuntime
    runtime = CapabilityRuntime(project_root=tmp_path)
    if runtime._data_analyzer is None:
        pytest.skip('محلل البيانات غير متاح في البيئة')
    specs = {s['name']: s for s in runtime._data_analysis_tool_specs()}
    for name in ('analyze_local_correlations', 'analyze_local_distribution',
                 'analyze_local_group_compare'):
        spec = specs.get(name)
        assert spec, f'{name} غير مسجل في سجل الأدوات'
        assert spec['permission'] == 'privacy_read'
        assert spec['always_confirm'] is True and spec['local_only'] is True

    csv_path = tmp_path / 'data.csv'
    csv_path.write_text('عمرو,قيمة\nأ,1\nأ,3\nأ,2\nب,5\nب,7\nب,6\n', encoding='utf-8')
    corr = json.loads(specs['analyze_local_correlations']['fn']({'path': str(csv_path)}))
    assert corr['rows_analyzed'] == 6 and 'pairs' in corr
    dist = json.loads(specs['analyze_local_distribution']['fn'](
        {'path': str(csv_path), 'column': 'قيمة', 'bins': 4}))
    assert dist['n'] == 6 and dist['mean'] == 4.0 and len(dist['histogram']) == 4
    groups = json.loads(specs['analyze_local_group_compare']['fn'](
        {'path': str(csv_path), 'group_column': 'عمرو', 'value_column': 'قيمة'}))
    assert groups['rows_analyzed'] == 6 and len(groups['groups']) == 2
    by_group = {g['group']: g for g in groups['groups']}
    assert by_group['أ']['mean'] == 2.0 and by_group['ب']['mean'] == 6.0
    with pytest.raises(ValueError):
        specs['analyze_local_distribution']['fn']({'path': str(csv_path)})


# ---------------------------------- محاكي القرارات عبر الـHub (decision_simulator)
def test_hub_decision_simulator_end_to_end(tmp_path):
    hub = ExtraHubServices(tmp_path)
    assert any(row['key'] == 'decision_simulator' for row in hub.rows())
    hub.add_decision_scenario('آمن', [{'value': 100, 'probability': 1.0}])
    hub.add_decision_scenario('مخاطرة', [{'value': 0, 'probability': 0.5},
                                         {'value': 260, 'probability': 0.5}])
    res = hub.run_decision_simulation()
    assert res['ranking'][0] == 'مخاطرة'
    assert res['recommended'] == 'مخاطرة'
    assert 'التقديرات' in res['recommendation_note']
    with pytest.raises(ValueError):
        hub.add_decision_scenario('سيء', [{'value': 1, 'probability': 0.5}])
    assert hub.clear_decision_scenarios() == {'status': 'ok', 'cleared': 2}
    with pytest.raises(ValueError):
        hub.run_decision_simulation()
