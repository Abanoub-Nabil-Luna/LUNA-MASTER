# -*- coding: utf-8 -*-
"""تهدئة الإشعارات (S-ADJ) — منع انفجار الإشعارات المتكررة.

الإشعارات المتلاحقة تُغرق المستخدم؛ هذه السياسة تسمح بإشعار لكل
مفتاح بعد فترة هدوء معلنة، مع تجاوز واحد للطوارئ (bypass) — حتمية
من الطوابع الممرّة وبلا ساعة داخلية.

العقد:
- القرار: allow / suppressed — المفتاح مثال: "sync-failed".
- الهادئ: مضى ≥ cooldown_seconds منذ آخر مسموح للمفتاح ⇒ سماح.
- bypass=True يسمح دائمًا ويعيد ضبط المؤقت (للطوارئ فقط).
- الحالة تُدار من الخارج عبر إرجاع last_allowed؛ الوحدة نقية.
"""
from __future__ import annotations

from modules.core.veio_event_query import parse_ts

__all__ = ["CooldownError", "decide_notification", "MIN_COOLDOWN", "DEFAULT_COOLDOWN"]

MIN_COOLDOWN = 5
DEFAULT_COOLDOWN = 300


class CooldownError(ValueError):
    """تهدئة غير صالحة — رسائل عربية."""


def decide_notification(
    key: object,
    now_iso: str,
    last_allowed_iso: str = "",
    cooldown_seconds: int = DEFAULT_COOLDOWN,
    bypass: bool = False,
) -> "dict":
    """يقرر إشعارًا واحدًا — حتمي بالطوابع، بلا حالة داخلية."""
    key_text = str(key).strip() if isinstance(key, str) else ""
    if not key_text:
        raise CooldownError("مفتاح الإشعار مطلوب")
    if not isinstance(cooldown_seconds, int) or isinstance(cooldown_seconds, bool) or cooldown_seconds < MIN_COOLDOWN:
        raise CooldownError(f"مدة الهدوء ≥ {MIN_COOLDOWN} ثانية: {cooldown_seconds!r}")
    now = parse_ts(now_iso)
    if now is None:
        raise CooldownError(f"طابع الآن غير صالح: {now_iso!r}")
    if bypass:
        return {"allowed": True, "reason": "تجاوز طوارئ", "reset": True}
    if not last_allowed_iso:
        return {"allowed": True, "reason": "أول إشعار للمفتاح", "reset": False}
    last = parse_ts(last_allowed_iso)
    if last is None:
        raise CooldownError(f"طابع آخر إشعار غير صالح: {last_allowed_iso!r}")
    elapsed = (now - last).total_seconds()
    if elapsed >= cooldown_seconds:
        return {"allowed": True, "reason": f"مضى {int(elapsed)} ثانية", "reset": False}
    return {"allowed": False, "reason": f"داخل فترة الهدوء ({int(elapsed)}/{cooldown_seconds})",
            "reset": False}


def summarize_decisions(decisions: "list") -> "dict":
    """ملخص دفعة قرارات: سماح/كتم + مفاتيح مكتومة — حتمي مفروز."""
    allowed = 0
    suppressed = 0
    suppressed_keys: "set" = set()
    for decision in decisions:
        if not isinstance(decision, dict) or "allowed" not in decision:
            raise CooldownError("قرار غير صالح في الدفعة")
        if decision["allowed"]:
            allowed += 1
        else:
            suppressed += 1
            if decision.get("key"):
                suppressed_keys.add(str(decision["key"]))
    return {"allowed": allowed, "suppressed": suppressed,
            "suppressed_keys": sorted(suppressed_keys)}
