# -*- coding: utf-8 -*-
"""وحدة VEIO — خريطة أسباب الكتم (veio_mute_reason_map).

جدول حرفي من رمز سبب الكتم إلى نصه العربي الموجّه للمستخدم —
نصوص خالصة.

العقد:
- الأسباب المدعومة حرفيًا: mic_denied وstorage_full وbattery_low
  وuser_request وfocus_mode.
- النصوص عربية كاملة جمل؛ وغير المعروف يعيد نص الاحتياط "سبب
  غير محدد" دون رفع خطأ.
- المطابقة بعد الاقتطاع والحالة الصغيرة؛ وغير النص مرفوض.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict

__all__ = ["MuteReasonError", "MUTE_REASONS", "FALLBACK_REASON", "mute_reason_text"]


class MuteReasonError(ValueError):
    """خطأ خريطة الكتم — الرسائل عربية للمستخدم."""


FALLBACK_REASON = "سبب غير محدد"

MUTE_REASONS: Dict[str, str] = {
    "mic_denied": "لم يُمنح إذن الميكروفون فتم كتم الصوت.",
    "storage_full": "امتلأت مساحة التسجيل فأوقفنا التسجيل مؤقتًا.",
    "battery_low": "البطارية منخفضة فعلّقنا المهام الصوتية.",
    "user_request": "بطلبك تم كتم الإشعارات الصوتية.",
    "focus_mode": "وضع التركيز مفعّل فأصبحنا صامتين.",
}


def mute_reason_text(reason: str) -> str:
    """يعيد النص العربي لسبب الكتم أو نص الاحتياط.

    أمثلة:
    - "user_request" تعطي جملة الطلب الصريح، و"xyz" تعطي "سبب
      غير محدد".

    العقد: النتيجة من جدول الخمسة أو الاحتياط؛ وحتمية كاملة.
    """
    if not isinstance(reason, str):
        raise MuteReasonError("سبب الكتم يجب أن يكون نصًا، ووصل: " + type(reason).__name__)
    lowered = reason.strip().lower()
    return MUTE_REASONS.get(lowered, FALLBACK_REASON)
