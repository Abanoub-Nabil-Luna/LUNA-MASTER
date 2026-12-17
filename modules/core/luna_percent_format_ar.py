# -*- coding: utf-8 -*-
"""وحدة LUNA — تنسيق النسب المئوية العربية (luna_percent_format_ar).

ينسّق نسبة بين 0 و1 إلى نص مئوي: بالأرقام الغربية والرمز % أو
بالأرقام العربية-الهندية والرمز ٪ — بتقريب نصفي لأعلى على عدد
المنازل العشرية المطلوب (0..2).

العقد:
- النسبة عدد بين 0 و1 (وتقبل 0 و1 صحيحين)؛ وما خارجه أو المنطقية
  مرفوضة.
- المنازل 0..2 فقط؛ والتقريب نصفي لأعلى على القيمة المئوية مضروبة
  بقوة عشرة المنازل.
- الصورة العربية تحول الأرقام فقط وتستبدل % بـ ٪.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["PercentError", "ARABIC_INDIC", "format_percent", "format_percent_ar"]


class PercentError(ValueError):
    """خطأ تنسيق النسب — الرسائل عربية للمستخدم."""


ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩"


def _require_fraction(fraction) -> float:
    """يفرض نسبة عددية بين 0 و1 دون منطقية ويعيدها float."""
    if isinstance(fraction, bool) or not isinstance(fraction, (int, float)):
        raise PercentError("النسبة يجب أن تكون عددًا، ووصل: " + type(fraction).__name__)
    if fraction < 0 or fraction > 1:
        raise PercentError("النسبة يجب أن تكون بين 0 و1، ووصلت: " + str(fraction))
    return float(fraction)


def _require_decimals(decimals) -> None:
    """يفرض منازل صحيحة بين 0 و2."""
    if not isinstance(decimals, int) or isinstance(decimals, bool):
        raise PercentError("عدد المنازل يجب أن يكون عددًا صحيحًا")
    if decimals < 0 or decimals > 2:
        raise PercentError("عدد المنازل يجب أن يكون بين 0 و2، ووصل: " + str(decimals))


def _scaled_text(percent_value: float, decimals: int) -> str:
    """يقرب نصفيًا لأعلى وينسّق بعدد المنازل المطلوب."""
    scale = 10 ** decimals
    scaled = int(percent_value * scale + 0.5)
    if decimals == 0:
        return str(scaled)
    whole, frac = divmod(scaled, scale)
    return str(whole) + "." + format(frac, "0" + str(decimals) + "d")


def format_percent(fraction, decimals: int = 0) -> str:
    """ينسّق النسبة بالأرقام الغربية ورمز %.

    أمثلة:
    - 0.5 تعطي "50%" و0.333 بعُشر واحد تعطي "33.3%".
    - 0.125 تعطي "13%" بتقريب نصفي لأعلى.

    العقد: النص ينتهي بـ % دائمًا؛ و100% للواحد الصحيح.
    """
    value = _require_fraction(fraction)
    _require_decimals(decimals)
    return _scaled_text(value * 100, decimals) + "%"


def format_percent_ar(fraction, decimals: int = 0) -> str:
    """ينسّق النسبة بالأرقام العربية-الهندية ورمز ٪.

    العقد: كل رقم في format_percent يُقابَل هنديةً و% تصير ٪.
    """
    western = format_percent(fraction, decimals)
    out = []
    for ch in western:
        if ch in ARABIC_INDIC:
            out.append(ARABIC_INDIC[ARABIC_INDIC.index(ch)])
        elif ch == ".":
            out.append(".")
        elif ch == "%":
            out.append("٪")
        else:
            out.append(ch)
    return "".join(out)
