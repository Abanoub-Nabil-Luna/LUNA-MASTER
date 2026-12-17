# -*- coding: utf-8 -*-
"""وحدة VEIO — زوج تقدم التحويل (veio_transfer_progress_pair).

يقارن تقدمَي طرفي تحويل (مرسل/مستقبل) ويصدر قرارًا حتميًا:
مكتمل، متوافق، متباعد — أرقام خالصة.

العقد:
- النسبتان عددان حقيقيان ضمن 0..100؛ وخارجهما مرفوض برسالة
  تذكر الحد.
- مكتمل: كلتا النسبتين 100؛ متوافق: الفرق ≤ 5؛ متباعد: ما عدا
  ذلك.
- القرار بالمفاتيح: status وgap.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["TransferPairError", "SYNC_TOLERANCE", "transfer_pair_verdict"]


class TransferPairError(ValueError):
    """خطأ زوج التقدم — الرسائل عربية للمستخدم."""


SYNC_TOLERANCE = 5


def _require_percent(value, name: str) -> None:
    """يفرض نسبة صحيحة 0..100 غير منطقية."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TransferPairError(name + " يجب أن يكون عددًا")
    if value < 0 or value > 100:
        raise TransferPairError(name + " يجب أن يكون بين 0 و100، ووصل: " + str(value))


def transfer_pair_verdict(sender_percent: float, receiver_percent: float) -> dict:
    """يقارن تقدم الطرفين ويصدر القرار.

    أمثلة:
    - (100, 100) تعطي "مكتمل"، و(50, 53) تعطي "متوافق"، و(50, 90)
      تعطي "متباعد".

    العقد: التسامح الحرفي 5؛ والقرار من الثلاثة حصرًا.
    """
    _require_percent(sender_percent, "نسبة المرسل")
    _require_percent(receiver_percent, "نسبة المستقبل")
    gap = abs(float(sender_percent) - float(receiver_percent))
    if sender_percent == 100 and receiver_percent == 100:
        status = "مكتمل"
    elif gap <= SYNC_TOLERANCE:
        status = "متوافق"
    else:
        status = "متباعد"
    return {"status": status, "gap": gap}
