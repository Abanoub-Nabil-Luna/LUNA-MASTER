# -*- coding: utf-8 -*-
"""وكيل متصفح اختياري على محرك browser-use (MIT) — خلف الصلاحيات المركزية.

المبدأ (سياسة الصدق): هذه الوحدة لا تثبّت شيئًا ولا تنزّل شيئًا. بدون
تثبيت browser-use تعلن عدم التوفر بصراحة (ok=False وسبب واضح) ولا تدّعي
أي تنفيذ. الصلاحية الحاكمة (app_control) تُطلب من المستدعي في
main._build_agent_tools قبل استدعاء run_browser_task أصلًا.
"""
from __future__ import annotations

import os

BROWSER_AGENT_ENV = 'LOKY_BROWSER_AGENT'
DEFAULT_MAX_STEPS = 12
MAX_STEPS_CAP = 30


def browser_use_available() -> bool:
    """هل مكتبة browser-use قابلة للاستيراد هنا؟ (فحص فقط، بلا تنفيذ)"""
    try:
        import browser_use  # noqa: F401
        return True
    except Exception:  # noqa: BLE001
        return False


def _build_llm():
    """يحاول بناء مزود LLM متوافق مع browser-use من البيئة أو يرجع None."""
    if not os.getenv('OPENAI_API_KEY', '').strip():
        return None
    try:
        from langchain_openai import ChatOpenAI  # type: ignore
    except Exception:  # noqa: BLE001
        return None
    model = os.getenv('OPENAI_MODEL', '').strip() or 'gpt-4o-mini'
    try:
        return ChatOpenAI(model=model, temperature=0)
    except Exception:  # noqa: BLE001
        return None


def run_browser_task(task: str, *, max_steps: int = DEFAULT_MAX_STEPS, llm=None) -> dict:
    """ينفذ مهمة متصفح نصية عبر browser-use ويُرجع نتيجة موحدة صادقة.

    القاموس الموحد: {ok, engine, result|error, steps}. أي عائق (مكتبة
    غائبة، لا مزود، فشل تشغيل) يظهر ok=False مع سبب واضح — لا ادعاء نجاح.
    """
    task = str(task or '').strip()
    if not task:
        return {'ok': False, 'engine': 'browser-use', 'error': 'المهمة فارغة.', 'steps': 0}
    try:
        max_steps = max(1, min(int(max_steps), MAX_STEPS_CAP))
    except (TypeError, ValueError):
        max_steps = DEFAULT_MAX_STEPS
    try:
        from browser_use import Agent  # type: ignore
    except Exception as exc:  # noqa: BLE001
        return {'ok': False, 'engine': 'browser-use',
                'error': 'browser-use غير مثبت أو فشل استيراده: ' + str(exc),
                'steps': 0}
    agent_llm = llm if llm is not None else _build_llm()
    if agent_llm is None:
        return {'ok': False, 'engine': 'browser-use',
                'error': 'لا يوجد مزود LLM متاح لوكيل المتصفح — اضبط OPENAI_API_KEY '
                         '(مع langchain-openai) أو مرّر llm صريحًا.',
                'steps': 0}
    try:
        agent = Agent(task=task, llm=agent_llm)
        history = agent.run(max_steps=max_steps)
    except Exception as exc:  # noqa: BLE001
        return {'ok': False, 'engine': 'browser-use', 'error': str(exc), 'steps': 0}
    try:
        result_text = str(history.final_result() or '')
    except Exception:  # noqa: BLE001
        result_text = str(history)
    return {'ok': True, 'engine': 'browser-use', 'result': result_text, 'steps': max_steps}
