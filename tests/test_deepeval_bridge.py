# -*- coding: utf-8 -*-
"""اختبارات جسر deepeval الاختياري: تفويض صريح + قضاة fakes محلية بلا شبكة."""
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'modules' / 'core'))

import loky_deepeval as G  # noqa: E402


class _FakeMetric:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.score = None
        self.reason = ''
        self.measured = None

    def measure(self, tc):
        self.measured = tc
        self.score = 0.9
        self.reason = 'ok'


class _FakeCorrectness(_FakeMetric):
    pass


class _FakeGEval(_FakeMetric):
    pass


class _FakeBaseLLM:
    pass


@pytest.fixture
def fake_deepeval(monkeypatch):
    metrics = types.ModuleType('deepeval.metrics')
    metrics.CorrectnessMetric = _FakeCorrectness
    metrics.GEval = _FakeGEval
    test_case = types.ModuleType('deepeval.test_case')
    test_case.LLMTestCase = lambda **kw: types.SimpleNamespace(**kw)
    test_case.LLMTestCaseParams = types.SimpleNamespace(INPUT='INPUT', ACTUAL_OUTPUT='ACTUAL_OUTPUT')
    models = types.ModuleType('deepeval.models')
    models.DeepEvalBaseLLM = _FakeBaseLLM
    root = types.ModuleType('deepeval')
    root.metrics = metrics
    root.test_case = test_case
    root.models = models
    monkeypatch.setitem(sys.modules, 'deepeval', root)
    monkeypatch.setitem(sys.modules, 'deepeval.metrics', metrics)
    monkeypatch.setitem(sys.modules, 'deepeval.test_case', test_case)
    monkeypatch.setitem(sys.modules, 'deepeval.models', models)


def test_enrich_report_is_noop_without_opt_in(fake_deepeval):
    report = {'results': [{'id': 'x', 'prompt': 'p', 'answer': 'a'}]}
    out = G.enrich_report(report, lambda q: 'llm')
    assert out is report and 'deepeval' not in out


def test_enrich_report_records_skip_when_not_installed(monkeypatch, fake_deepeval):
    monkeypatch.setenv('LOKY_DEEPEVAL', '1')
    import builtins
    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == 'deepeval':
            raise ImportError('no deepeval')
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, '__import__', fake_import)
    report = {'results': []}
    out = G.enrich_report(report, lambda q: 'llm')
    assert 'غير مثبت' in out['deepeval']['skipped']


def test_evaluate_cases_requires_opt_in(fake_deepeval):
    with pytest.raises(G.DeepEvalBridgeError):
        G.evaluate_cases([{'input': 'q', 'actual_output': 'a'}], lambda q: 'llm')


def test_evaluate_cases_runs_metrics_and_isolates_failures(monkeypatch, fake_deepeval):
    monkeypatch.setenv('LOKY_DEEPEVAL', '1')

    class _HalfBrokenGEval(_FakeGEval):
        def measure(self, tc):
            if tc.input == 'bad':
                raise RuntimeError('boom')
            self.score = 0.9
            self.reason = 'ok'

    sys.modules['deepeval.metrics'].GEval = _HalfBrokenGEval
    out = G.evaluate_cases(
        [{'input': 'good', 'actual_output': 'a'}, {'input': 'bad', 'actual_output': 'a'}],
        lambda q: 'llm',
    )
    assert out['engine'] == 'deepeval' and out['judge'] == 'veio-local-llm'
    scores_good = out['cases'][0]['scores']
    scores_bad = out['cases'][1]['scores']
    assert scores_good[0]['score'] == 0.9
    assert scores_bad[0]['score'] is None and scores_bad[0]['error'] == 'RuntimeError'


def test_expected_output_enables_correctness_metric(monkeypatch, fake_deepeval):
    monkeypatch.setenv('LOKY_DEEPEVAL', '1')
    out = G.evaluate_cases([{'input': 'q', 'actual_output': 'a', 'expected_output': 'e'}], lambda q: 'llm')
    names = [s['metric'] for s in out['cases'][0]['scores']]
    assert names == ['GEval-Relevancy', 'CorrectnessMetric']


def test_judge_llm_wraps_local_llm_and_parses_schema(fake_deepeval):
    judge = G._build_judge_llm(lambda p: 'بادئة {"verdict": "yes"} نهاية')
    assert judge.get_model_name() == 'veio-local-llm'
    assert judge.generate('p') == 'بادئة {"verdict": "yes"} نهاية'


def test_judge_llm_rejects_non_json_with_schema(fake_deepeval):
    judge = G._build_judge_llm(lambda p: 'نص بلا JSON')

    class _Schema:
        pass

    with pytest.raises(G.DeepEvalBridgeError):
        judge.generate('p', schema=_Schema)


def test_telemetry_is_silenced_by_default(monkeypatch, fake_deepeval):
    monkeypatch.setenv('LOKY_DEEPEVAL', '1')
    monkeypatch.delenv('DEEPEVAL_TELEMETRY_OPT_OUT', raising=False)
    G.evaluate_cases([{'input': 'q', 'actual_output': 'a'}], lambda q: 'llm')
    import os
    assert os.environ.get('DEEPEVAL_TELEMETRY_OPT_OUT') == '1'
