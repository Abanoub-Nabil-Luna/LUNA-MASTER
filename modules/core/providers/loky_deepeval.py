# -*- coding: utf-8 -*-
"""رأي ثانٍ اختياري بمقاييس deepeval (Apache-2.0) فوق الاختبار الذاتي المحلي.

القواعد:
- اختيار صريح: LOKY_DEEPEVAL=1. بدونها لا يُستدعى deepeval إطلاقًا ولا يتغير أي سلوك.
- بلا شبكة افتراضيًا: القاضي هو نفس مزوّد LLM المحلي (نفس الـllm callable في run_eval)
  عبر غلاف DeepEvalBaseLLM — لا مفاتيح API ولا خدمات سحابية ولا تنزيل نماذج.
- المقاييس المستخدمة قضاة LLM فقط (GEval + CorrectnessMetric). المقاييس التي تعتمد
  على مضمّن بعيد (مثل AnswerRelevancy) مستبعدة عمدًا حفاظًا على قاعدة "لا شبكة".
- التليمتري مُعطَّل: DEEPEVAL_TELEMETRY_OPT_OUT=1 يُضبط داخل هذه الوحدة افتراضيًا.
"""
from __future__ import annotations

import json
import os
import re


class DeepevalBridgeError(RuntimeError):
    """خطأ في جسر deepeval الاختياري."""


def is_available() -> tuple[bool, str]:
    """هل حزمة deepeval مثبتة؟ (بدون أي اتصال شبكة)"""
    try:
        import deepeval  # noqa: F401
    except ImportError:
        return False, 'deepeval غير مثبت (requirements-optional.txt).'
    return True, ''


def _opted_in() -> bool:
    return os.getenv('LOKY_DEEPEVAL', '').strip() == '1'


def _silence_telemetry() -> None:
    """تعطيل تليمتري/تحذيرات deepeval ما لم يقرر المستخدم عكس ذلك صراحة."""
    os.environ.setdefault('DEEPEVAL_TELEMETRY_OPT_OUT', '1')
    os.environ.setdefault('DEEPEVAL_UPDATE_WARNING_OPT_OUT', '1')


def _extract_json(text: str):
    m = re.search(r'\{.*\}', text, re.DOTALL)
    if not m:
        raise DeepevalBridgeError('مخرجات القاضي المحلي ليست JSON صالحًا.')
    return json.loads(m.group(0))


def _build_judge_llm(llm):
    """غلاف DeepEvalBaseLLM حول مزوّد LLM المحلي نفسه (بلا أي خدمة سحابية)."""
    from deepeval.models import DeepEvalBaseLLM

    class _VeioLocalJudge(DeepEvalBaseLLM):
        def load_model(self):
            return llm

        def generate(self, prompt, schema=None):
            raw = str(llm(prompt))
            if schema is None:
                return raw
            data = _extract_json(raw)
            validate = getattr(schema, 'model_validate', None)
            if callable(validate):
                return validate(data)
            return data

        async def a_generate(self, prompt, schema=None):
            return self.generate(prompt, schema=schema)

        def get_model_name(self):
            return 'veio-local-llm'

    return _VeioLocalJudge()


def evaluate_cases(cases: list[dict], llm) -> dict:
    """تشغيل قضاة deepeval المحليين على حالات {input, actual_output, expected_output?}.

    كل مقياس يُستدعى معزولًا: فشل مقياس لا يُفشل الباقي، ويُسجّل كخطأ صريح بدل
    أي انهيار صامت.
    """
    if not _opted_in():
        raise DeepevalBridgeError('deepeval اختياري: يتطلب LOKY_DEEPEVAL=1.')
    ok, reason = is_available()
    if not ok:
        raise DeepevalBridgeError(reason)
    _silence_telemetry()
    from deepeval.metrics import CorrectnessMetric, GEval
    from deepeval.test_case import LLMTestCase, LLMTestCaseParams

    judge = _build_judge_llm(llm)
    out = []
    for i, case in enumerate(cases or []):
        case = case if isinstance(case, dict) else {}
        tc = LLMTestCase(
            input=str(case.get('input') or ''),
            actual_output=str(case.get('actual_output') or ''),
            expected_output=str(case['expected_output']) if case.get('expected_output') else None,
        )
        metrics = [
            ('GEval-Relevancy', GEval(
                name='Relevancy',
                criteria='هل الإجابة متعلقة فعليًا بسؤال المستخدم وتجيب عنه؟',
                evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT],
                model=judge, threshold=0.5,
            )),
        ]
        if case.get('expected_output'):
            metrics.append(('CorrectnessMetric', CorrectnessMetric(model=judge, threshold=0.5)))
        scores = []
        for name, metric in metrics:
            try:
                metric.measure(tc)
                scores.append({
                    'metric': name,
                    'score': getattr(metric, 'score', None),
                    'reason': str(getattr(metric, 'reason', '') or '')[:240],
                })
            except Exception as exc:  # noqa: BLE001
                scores.append({'metric': name, 'score': None, 'error': type(exc).__name__})
        out.append({'index': i, 'input': tc.input[:160], 'scores': scores})
    return {'engine': 'deepeval', 'judge': 'veio-local-llm', 'cases': out}


def enrich_report(report: dict, llm) -> dict:
    """نقطة الربط في loky_eval.run_eval: إثراء التقرير عند الطلب الصريح فقط.

    بدون LOKY_DEEPEVAL=1 يُعاد التقرير كما هو تمامًا. عند التفويض مع غياب الحزمة
    أو فشل داخلي يُسجّل السبب صراحة في report['deepeval'] — لا فشل صامت.
    """
    if not _opted_in():
        return report
    try:
        cases = [
            {
                'input': r.get('prompt') or str(r.get('id') or ''),
                'actual_output': str(r.get('answer') or ''),
            }
            for r in report.get('results', []) if isinstance(r, dict)
        ]
        report['deepeval'] = evaluate_cases(cases, llm)
    except DeepevalBridgeError as exc:
        report['deepeval'] = {'skipped': str(exc)}
    except Exception as exc:  # noqa: BLE001
        report['deepeval'] = {'skipped': f'خطأ غير متوقع: {type(exc).__name__}'}
    return report
