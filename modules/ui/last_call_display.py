# -*- coding: utf-8 -*-
"""تنسيق ملخص آخر نداء للنموذج — نظام #26 (ai_model_intelligence).

نص عربي واحد جاهز للواجهة من last_call_summary وestimate_last_cost الحقيقيتين:
المزود والنموذج الفعليان، زمن النداء، حالة fallback، والتكلفة التقديرية فقط حين
يتوفر استخدام مُعلن وسعر مرجعي مسجَّل — وإلا الحالة الصادقة بلا رقم مخترع.
بلا أسرار إطلاقًا: أسماء وأزمنة وحالات فقط.
"""
from __future__ import annotations

from typing import Any

from modules.ui.i18n import active_language, translate_text


def _tr(value: str) -> str:
    return translate_text(value, active_language())


def format_last_call(summary: Any, cost: Any) -> str:
    """يحوّل ملخصي آخر نداء والتكلفة إلى سطر عرض واحد — أو سلسلة فارغة إن لا شيء."""
    if not isinstance(summary, dict) or not summary.get("model"):
        return ""
    parts: list[str] = [
        _tr("آخر نداء: ") + f"{summary.get('provider')}/{summary.get('model')}",
        f"{float(summary.get('total_seconds') or 0):.1f} " + ("s" if active_language() == "en" else "ث"),
    ]
    if summary.get("fallback_used"):
        parts.append("Fallback" if active_language() == "en" else "بديل")
    if isinstance(cost, dict):
        if cost.get("status") == "ok" and cost.get("cost_usd") is not None:
            approx = _tr("تقريبية") if cost.get("approximate") else _tr("معلنة")
            parts.append(_tr("تكلفة تقديرية ≈") + f"{float(cost['cost_usd']):.4f}$ ({approx})")
        elif cost.get("note"):
            parts.append(_tr("التكلفة: ") + str(cost["note"]))
    return " · ".join(parts)


__all__ = ["format_last_call"]
