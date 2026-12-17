# -*- coding: utf-8 -*-
"""وحدة VEIO — قواعد إخفاء الحقول (veio_field_mask_rules).

تخفي قيمًا حساسة بالعرض: إخفاء جزئي مع إبقاء أول وآخر محرف، وإخفاء
بريد إلكتروني مع إبقاء النطاق، وإخفاء كامل للأسرار — قواعد عرض
خالصة بلا تخزين ولا شبكة.

العقد:
- الإخفاء الجزئي يبقي أول keep_start وآخر keep_end محرفًا، وما بينهما
  محارف إخفاء؛ وإذا بلغ المجموع طول القيمة تقنّع بالكامل.
- القيمة الأقصر من المجموع تقنّع بالكامل؛ والقيمة الفارغة تعطي فارغًا.
- البريد يجب أن يحوي @ واحدًا بين محلي غير فارغ ونطاق غير فارغ؛
  والمحلي يُخفى إلا محرفه الأول والنطاق يظهر كما هو.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["MaskError", "DEFAULT_MASK_CHAR", "mask_value", "mask_email", "mask_secret"]


class MaskError(ValueError):
    """خطأ إخفاء الحقول — الرسائل عربية للمستخدم."""


DEFAULT_MASK_CHAR = "•"


def _require_text(value) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(value, str):
        raise MaskError("القيمة يجب أن تكون من نوع str، ووصل: " + type(value).__name__)


def _require_keep(keep, name: str) -> None:
    """يفرض عددًا صحيحًا غير سالب دون منطقية."""
    if not isinstance(keep, int) or isinstance(keep, bool):
        raise MaskError("قيمة " + name + " يجب أن تكون عددًا صحيحًا")
    if keep < 0:
        raise MaskError("قيمة " + name + " لا يمكن أن تكون سالبة")


def _require_mask_char(mask_char) -> None:
    """يفرض محرف إخفاء مفردًا."""
    if not isinstance(mask_char, str) or len(mask_char) != 1:
        raise MaskError("محرف الإخفاء يجب أن يكون محرفًا واحدًا")


def mask_value(value: str, keep_start: int = 1, keep_end: int = 1, mask_char: str = DEFAULT_MASK_CHAR) -> str:
    """يخفي وسط القيمة مع إبقاء طرفيها حسب المطلوب.

    أمثلة:
    - "secretkey" (1، 1) تعطي "s•••••••y".
    - "ab" تعطي "••" لأنها أقصر من المحفوظات.

    العقد: طول الناتج = طول القيمة دائمًا؛ والمحارف المحفوظة هي
    الأولى والأخيرة بالترتيب.
    """
    _require_text(value)
    _require_keep(keep_start, "المحفوظ الأول")
    _require_keep(keep_end, "المحفوظ الأخير")
    _require_mask_char(mask_char)
    if value == "":
        return ""
    if keep_start + keep_end >= len(value):
        return mask_char * len(value)
    middle = len(value) - keep_start - keep_end
    return value[:keep_start] + mask_char * middle + value[len(value) - keep_end:]


def mask_email(email: str, mask_char: str = DEFAULT_MASK_CHAR) -> str:
    """يخفي محلي البريد ما عدا محرفه الأول ويبقي النطاق.

    أمثلة:
    - "user@example.com" تعطي "u•••@example.com".

    العقد: @ واحد بالضبط؛ ومحلي ونطاق غير فارغين؛ وإلا رُفض الطلب.
    """
    _require_text(email)
    _require_mask_char(mask_char)
    if email.count("@") != 1:
        raise MaskError("البريد يجب أن يحوي @ واحدًا بالضبط")
    local, domain = email.split("@")
    if local == "" or domain == "":
        raise MaskError("المحلي والنطاق يجب أن يكونا غير فارغين حول @")
    if len(local) == 1:
        masked_local = local
    else:
        masked_local = local[0] + mask_char * (len(local) - 1)
    return masked_local + "@" + domain


def mask_secret(value: str, mask_char: str = DEFAULT_MASK_CHAR) -> str:
    """يخفي القيمة كاملةً دون استثناء أي طرف.

    العقد: طول الناتج = طول القيمة؛ والقيمة الفارغة تعطي فارغًا.
    """
    _require_text(value)
    _require_mask_char(mask_char)
    return mask_char * len(value)
