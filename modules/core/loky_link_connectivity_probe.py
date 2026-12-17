# -*- coding: utf-8 -*-
"""فاحص اتصال محلي — النظام #21 (خادم محلي فقط، 127.0.0.1).

تحقق عنوان خادم محلي (مضيف/منفذ)، قرارات فحص ping حسب
الحالة، ومنع أي عنوان خارجي قطعًا. حتمي بلا شبكة.
"""

from __future__ import annotations

from typing import Any, Dict

ALLOWED_HOSTS = {"127.0.0.1", "localhost"}
MIN_PORT = 1024
MAX_PORT = 65535


class ConnectivityError(ValueError):
    """خطأ تحقق في فاحص الاتصال."""


def validate_endpoint(host: str, port: Any) -> Dict[str, Any]:
    """تحقق نقطة نهاية محلية فقط؛ يعيد قاموس قرار عربي."""
    if host not in ALLOWED_HOSTS:
        return {"valid": False, "reason": "المضيف غير مسموح: محلي فقط (127.0.0.1)"}
    try:
        p = int(port)
    except (TypeError, ValueError):
        return {"valid": False, "reason": "المنفذ غير رقمي"}
    if not MIN_PORT <= p <= MAX_PORT:
        return {"valid": False, "reason": "المنفذ خارج 1024..65535"}
    return {"valid": True, "reason": "", "host": host, "port": p}


def probe_plan(state: str, backoff_ms: int = 0) -> Dict[str, Any]:
    """خطة فحص حسب حالة الاتصال المعروفة.

    الحالات: up (فحص دوري 30ث)، degraded (10ث)، down
    (تراجع أسي من backoff_ms حتى سقف 60ث).
    """
    if state == "up":
        return {"probe_after_ms": 30_000, "expected": "ping"}
    if state == "degraded":
        return {"probe_after_ms": 10_000, "expected": "ping"}
    if state == "down":
        nxt = max(1_000, min(int(backoff_ms) * 2 if backoff_ms else 1_000, 60_000))
        return {"probe_after_ms": nxt, "expected": "ping"}
    raise ConnectivityError("حالة غير معروفة: " + str(state))


def classify_rtt(rtt_ms: Any) -> str:
    """تصنيف زمن استجابة محلي: ممتاز/جيد/بطيء/غير معروف."""
    try:
        r = float(rtt_ms)
    except (TypeError, ValueError):
        raise ConnectivityError("زمن استجابة غير رقمي")
    if r < 0:
        raise ConnectivityError("زمن استجابة سالب")
    if r <= 5:
        return "ممتاز"
    if r <= 50:
        return "جيد"
    if r <= 500:
        return "بطيء"
    return "ضعيف جدًا"
