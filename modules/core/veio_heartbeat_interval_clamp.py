# -*- coding: utf-8 -*-
"""وحدة VEIO — تقييد فترة النبضة (veio_heartbeat_interval_clamp).

يقيد فترة النبضة بالثواني داخل حدود ثابتة ويوثق التغيير، حتميًا.

العقد:
- الحدود 5 إلى 300 ثانية حصرًا؛ والناتج دائمًا داخلها.
- التقييد لا يغير القيمة الصالحة؛ وchanged تعلم إن حُرّكت.
- الناتج قاموس ثابت المفاتيح: value وchanged.
- المدخل عدد صحيح؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة فعلية.
"""

__all__ = ["HeartbeatClampError", "clamp_heartbeat_interval"]

_MIN_SECONDS = 5
_MAX_SECONDS = 300


class HeartbeatClampError(ValueError):
    """خطأ تقييد النبضة — الرسائل عربية للمستخدم."""


def clamp_heartbeat_interval(seconds):
    """يقيد الفترة داخل [5, 300] ويعيد الناتج وعلامة التغيير.

    أمثلة:
    - 30 تعطي {"value": 30, "changed": False}، و1 تعطي
      {"value": 5, "changed": True}، و999 تعطي
      {"value": 300, "changed": True}.

    العقد: value داخل الحدود حصرًا؛ وchanged صحيحة للقيم الحدية.
    """
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise HeartbeatClampError("الفترة يجب أن تكون عددًا صحيحًا")
    if seconds < _MIN_SECONDS:
        return {"value": _MIN_SECONDS, "changed": True}
    if seconds > _MAX_SECONDS:
        return {"value": _MAX_SECONDS, "changed": True}
    return {"value": seconds, "changed": False}
