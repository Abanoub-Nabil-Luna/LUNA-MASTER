# -*- coding: utf-8 -*-
"""تقييمات أعمق اختيارية (DeepEval — confident-ai/deepeval، Apache-2.0).

بيكمّل اختبار الذكاء الداخلي (loky_eval) مش بيستبدله: نفس الحالات ونفس الفحص الآلي
هو الحاكم (ground truth)، وDeepEval بيضيف تقييم جودة صياغة/اكتمال لكل إجابة عبر
GEval بنفس موديل التطبيق (لона متّصل بلابوابة التطبيق نفسها — بدون مفاتيح جديدة
ولا نداءات شبكية خارجة عن موديل المستخدم).

التفعيل صريح بالكامل: LOKY_EVAL_BACKEND=deepeval لأمر «اختبر ذكاءك».
الحزمة غير مثبتة → خطأ واضح (fail-closed) والتقييم الداخلي يفضل شغال كما هو.
"""
from __future__ import annotations

import time
from datetime import datetime
from typing import Callable

from loky_eval import CASES, Case, ToolAgent, default_tools


class DeepEvalError(RuntimeError):
    """خطأ في طبقة التقييم الاختياري DeepEval."""


def is_available() -> tuple[bool, str]:
    """هل حزمة deepeval مثبتة؟ (بدون أي اتصال)"""
    try:
        import deepeval  # noqa: F401
    except ImportError:
        return False, 'deepeval غير مثبت (requirements-optional.txt).'
    return True, ''


def combine_result(machine_ok: bool, machine_reason: str, dscore: float | None) -> tuple[bool, str]:
    """الفحص الآلي هو الحاكم؛ درجة DeepEval إشارة إضافية في السبب."""
    base = f"{'✓' if machine_ok else '✗'} {machine_reason}"
    if dscore is None:
        return machine_ok, base
    return machine_ok, f'{base} | جودة الصياغة (DeepEval): {dscore:.2f}'


def assemble(case_id: str, ok: bool, reason: str, steps: int, tools: list[str],
             answer: str, seconds: float, dscore: float | None) -> dict:
    d = {'id': case_id, 'ok': bool(ok), 'reason': reason, 'steps': int(steps),
         'tools': list(tools or []), 'answer': str(answer or '')[:160], 'seconds': round(seconds, 1)}
    if dscore is not None:
        d['deepeval'] = round(float(dscore), 3)
    return d


def _make_geval(llm: Callable[..., str], case_input: str, answer: str, threshold: float = 0.7):
    """يبني GEval لمقياس «اكتمال ووضوح الإجابة» فوق موديل التطبيق نفسه."""
    from deepeval.metrics import GEval
    from deepeval.test_case import LLMTestCase
    from deepeval.models import DeepEvalBaseLLM as _Base

    class _AppBaseLLM(_Base):  # موديل التطبيق نفسه — بدون مفاتيح جديدة ولا مزود إضافي
        def load_model(self):
            return llm

        def generate(self, prompt: str) -> str:
            return str(llm([{'role': 'user', 'content': str(prompt)}]))

        async def a_generate(self, prompt: str) -> str:
            return self.generate(prompt)

        def get_model_name(self) -> str:
            return 'luna-app-model'

    return GEval(
        name='اكتمال ووضوح الإجابة',
        criteria='هل الإجابة تعالج سؤال المستخدم معالجة صحيحة ومكتملة وواضحة بنفس لغة السؤال؟',
        evaluation_params=[LLMTestCase(input=case_input, actual_output=answer)],
        model=_AppBaseLLM(),
        threshold=threshold,
    )


def run_deepeval_eval(llm: Callable[..., str], cases: list[Case] | None = None,
                      progress: Callable[[str], None] = lambda s: None) -> dict:
    """نفس تدفق run_eval بالضبط + درجة GEval لكل حالة. الفشل الجزئي لا يُسقط التقرير."""
    ok, reason = is_available()
    if not ok:
        raise DeepEvalError(reason)
    cases = cases or CASES
    results = []
    started = time.time()
    for case in cases:
        env: dict = {}
        tools = case.tools_factory(env) if case.tools_factory else default_tools()
        agent = ToolAgent(llm, tools, confirm=lambda q: False, level='ask', max_steps=6, verify='never')
        t0 = time.time()
        dscore: float | None = None
        try:
            res = agent.run(case.prompt)
            m_ok, m_reason = case.check(res, env)
            try:
                metric = _make_geval(llm, case.prompt, res.text)
                metric.measure()
                dscore = float(metric.score) if metric.score is not None else None
            except Exception as exc:  # noqa: BLE001
                progress(f"⚠️ deepeval ({case.id}): {type(exc).__name__}")
                dscore = None
            ok_final, reason_final = combine_result(m_ok, m_reason, dscore)
            detail = assemble(case.id, ok_final, reason_final, len(res.steps), res.tools_used,
                              res.text, time.time() - t0, dscore)
        except Exception as exc:  # noqa: BLE001
            detail = assemble(case.id, False, f'خطأ: {type(exc).__name__}', 0, [], '', time.time() - t0, None)
        results.append(detail)
        progress(f"{'✅' if detail['ok'] else '❌'} {case.id}")
    passed = sum(1 for r in results if r['ok'])
    return {'time': datetime.now().isoformat(timespec='seconds'), 'passed': passed, 'total': len(results),
            'score': round(100 * passed / max(1, len(results))), 'seconds': round(time.time() - started, 1),
            'backend': 'deepeval', 'results': results}
