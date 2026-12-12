# -*- coding: utf-8 -*-
"""أغلفة نداء النماذج (بحث/تفكير/دراسة/جوال) — منتقاة حرفيًا من main.py (المرحلة 3، دفعة 25).

عقد ربط صارم بنمط الدفعات السابقة: `bind(**services)` يقبل
3 أسماء لا غير (فتبقى أجسام الدوال حرفية بلا أي تعديل) ويرفض
الناقص والزائد. كل الأسماء المربوطة تُقرأ وقت تنفيذ الدوال لا وقت التثبيت،
والربط في main قبل `app.exec()` — مكافئ لنطاق main السابق.
"""
from __future__ import annotations

from lok_model_router import ModelRouter, ModelRouterError
import sys, os, html, json, re, uuid, psutil, subprocess, asyncio, tempfile, threading, time

REQUIRED = (
    '_MOBILE_PROMPT',
    '_luna_model_complete',
    'build_system_prompt',
)
_bound: dict = {}

_MOBILE_PROMPT = None
_luna_model_complete = None
build_system_prompt = None

def bind(**services) -> None:
    """يربط خدمات الوحدة بالأسماء الأصلية — يرفض الناقص والزائد (fail-closed)."""
    missing = [name for name in REQUIRED if name not in services]
    extra = [name for name in services if name not in REQUIRED]
    if missing or extra:
        raise TypeError(f'llm_wrappers bind: missing={missing} extra={extra}')
    for name, value in services.items():
        globals()[name] = value
    _bound.update(services)


def bound() -> dict:
    """أسماء الخدمات المربوطة فعليًا (للحراسة والاختبارات)."""
    return dict(_bound)


def _thinking_llm(messages, task='reasoning'):
    purpose = task if task in {'verification', 'prediction'} else 'chat'
    temperature = 0.2 if task in {'reasoning', 'verification', 'prediction'} else 0.7
    return _luna_model_complete(messages, temperature=temperature,
                                 max_tokens=1536, purpose=purpose)


def web_llm(messages, max_tokens=1200):
    """نداء نموذج البحث عبر المزود النشط؛ يعمل داخل خيوط الخلفية فقط."""
    return _luna_model_complete(messages, temperature=0.2, max_tokens=max_tokens, purpose='research')


def study_llm(messages, purpose='study', max_tokens=1800):
    """نداء موحد لمهام الدراسة والتلخيص من خلال مزود VEIO الحالي."""
    return _luna_model_complete(messages, temperature=0.25, max_tokens=max_tokens, purpose=purpose)


def _verifier_router_factory(provider):
    return ModelRouter(provider=provider, fallbacks=[])


def _mobile_system_prompt():
    """برومبت النظام بيتبني من حاجات كتير (ذاكرة، ملف شخصي، نافذة نشطة…)؛ نخزّنه 30 ثانية عشان رد الموبايل ما يعيدش بناءه كل مرة."""
    now = time.monotonic()
    if not _MOBILE_PROMPT['text'] or now - _MOBILE_PROMPT['at'] > 30:
        _MOBILE_PROMPT.update(at=now, text=build_system_prompt())
    return _MOBILE_PROMPT['text']
