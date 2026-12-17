# -*- coding: utf-8 -*-
"""وحدة VEIO — منسّق مدد الزمن (veio_duration_formatter_ms).

يحوّل مدة بالملّي ثانية إلى نص مقروء بمكوّنات متدرجة (م.ث، ث، د،
س، ي) بقواعد صريحة: تحت الثانية ملّي ثوانٍ، وتحت الدقيقة ثوانٍ بعُشر
اختياري، وفوقها مكوّنات صحيحة بالأرضية مع حذف الأصفار.

العقد:
- المدة عدد صحيح ≥ 0؛ والقيم المنطقية وغير الصحيحة مرفوضة.
- التكوّن: ملّي ثانية < 1000؛ ثم ثوانٍ بعُشر واحد حتى < 60000؛
  ثم مكوّنات صحيحة (د/س/ي) بالأرضية مع تجاهل البواقي الصغيرة.
- المكوّن الصفري في التكوين المركّب يُحذف؛ وكل شيء صفري يعطي "0 م.ث".
- offscreen بالكامل: بلا واجهات ولا ساعة حقيقية.
"""

__all__ = ["DurationError", "format_duration"]


class DurationError(ValueError):
    """خطأ تنسيق المدد — الرسائل عربية للمستخدم."""


_MS_PER_SECOND = 1000
_MS_PER_MINUTE = 60 * 1000
_MS_PER_HOUR = 60 * 60 * 1000
_MS_PER_DAY = 24 * 60 * 60 * 1000


def _require_duration(ms) -> None:
    """يفرض مدة صحيحة غير سالبة دون منطقية."""
    if not isinstance(ms, int) or isinstance(ms, bool):
        raise DurationError("المدة يجب أن تكون عددًا صحيحًا، ووصل: " + type(ms).__name__)
    if ms < 0:
        raise DurationError("المدة لا يمكن أن تكون سالبة، ووصل: " + str(ms))


def _fmt_seconds_part(ms: int) -> str:
    """يعرض الثواني بعُشر واحد بتقريب نصفي ويحذف الكسر الصفري."""
    tenth = int(ms / 100 + 0.5)
    if tenth % 10 == 0:
        return str(tenth // 10)
    whole, frac = divmod(tenth, 10)
    return str(whole) + "." + str(frac)


def format_duration(ms: int) -> str:
    """يعرض المدة بأدق تمثيل مقروء حسب قواعد العقد.

    أمثلة:
    - 999 تعطي "999 م.ث"، و1500 تعطي "1.5 ث".
    - 90000 تعطي "1 د 30 ث"، و3600000 تعطي "1 س".

    العقد: نفس المدخل يعطي نفس النص دائمًا؛ والتقسيم بالأرضية في
    المكوّنات المركّبة؛ والوحدات بالترتيب الثابت ي/س/د/ث.
    """
    _require_duration(ms)
    if ms < _MS_PER_SECOND:
        return str(ms) + " م.ث"
    if ms < _MS_PER_MINUTE:
        return _fmt_seconds_part(ms) + " ث"
    parts = []
    if ms >= _MS_PER_DAY:
        days = ms // _MS_PER_DAY
        parts.append(str(days) + " ي")
        ms = ms % _MS_PER_DAY
    if ms >= _MS_PER_HOUR:
        hours = ms // _MS_PER_HOUR
        parts.append(str(hours) + " س")
        ms = ms % _MS_PER_HOUR
    if ms >= _MS_PER_MINUTE:
        minutes = ms // _MS_PER_MINUTE
        parts.append(str(minutes) + " د")
        ms = ms % _MS_PER_MINUTE
    seconds = ms // _MS_PER_SECOND
    if seconds > 0 or not parts:
        parts.append(str(seconds) + " ث")
    return " ".join(parts)
