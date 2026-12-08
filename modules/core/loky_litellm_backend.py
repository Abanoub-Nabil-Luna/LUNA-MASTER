# -*- coding: utf-8 -*-
"""بوابة مزوّدين موحّدة اختيارية (litellm — MIT للنواة) خلف موجّه المزوّدين.

القواعد:
- اختيار صريح: LOKY_PROVIDER_BACKEND=litellm يضيف مزوّد litellm كآخر احتياط في
  ProviderRouter. بدون المتغير لا يُستورد litellm إطلاقًا ولا يتغيّر أي سلوك.
- التراخيص (مراجعة حيّة 2026-12-08): نواة litellm مرخّصة MIT وفق ملف LICENSE
  الرسمي؛ مجلد litellm/enterprise/ مرخّص برخصة BerriAI التجارية المنفصلة —
  هذا الجسر لا يستورد أي كود من ذلك المجلد ولا يعتمد عليه إطلاقًا.
- المفاتيح تبقى في بيئة المستخدم ولا تُكتب في ملف أو لوج (المسار الحالي في
  loky_providers يمسحها من رسائل الأخطاء).
- التليمتري مُعطَّل: litellm.telemetry=False يُضبط قبل أي استدعاء.
"""
from __future__ import annotations

import os


class LiteLLMBackendError(RuntimeError):
    """خطأ في بوابة litellm الاختيارية."""


def is_available() -> tuple[bool, str]:
    """هل حزمة litellm مثبتة؟ (بدون أي اتصال شبكة)"""
    try:
        import litellm  # noqa: F401
    except ImportError:
        return False, 'litellm غير مثبت (requirements-optional.txt).'
    return True, ''


def opted_in() -> bool:
    """هل طلب المستخدم بوابة litellm صراحة؟"""
    return os.getenv('LOKY_PROVIDER_BACKEND', '').strip().lower() == 'litellm'


def completion(model: str, messages: list[dict], temperature: float = 0.7,
               max_tokens: int = 2048, timeout: float = 60.0) -> str:
    """استدعاء محادثة واحد عبر litellm — يرجّع نص الرد فقط.

    الأخطاء تُطبَّع في LiteLLMBackendError مع اسم نوع الخطأ فقط (بدون أي محتوى
    قد يحمل مفاتيح)، وقاطع الدائرة في ProviderRouter يتولى الباقي.
    """
    ok, reason = is_available()
    if not ok:
        raise LiteLLMBackendError(reason)
    import litellm

    litellm.telemetry = False
    try:
        response = litellm.completion(
            model=str(model or '').strip(),
            messages=list(messages or []),
            temperature=max(0.0, min(2.0, float(temperature))),
            max_tokens=max(1, int(max_tokens)),
            timeout=max(1.0, float(timeout)),
            num_retries=0,
        )
    except Exception as exc:  # noqa: BLE001
        raise LiteLLMBackendError(f'فشل استدعاء litellm: {type(exc).__name__}') from None
    try:
        return ((response.choices or [])[0].message.content or '').strip()
    except (AttributeError, IndexError) as exc:
        raise LiteLLMBackendError('استجابة litellm ببنية غير متوقعة.') from exc
