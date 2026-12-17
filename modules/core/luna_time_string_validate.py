# -*- coding: utf-8 -*-
"""وحدة LUNA — تحقق نص الوقت (luna_time_string_validate).

يتحقق أن النص وقت بصيغة ساعة:دقيقة على مدار 24 ساعة، حتميًا.

العقد:
- الصيغة حصرًا رقمان ثم نقطتان ثم رقمان مثل "09:30".
- الساعة 0 إلى 23 والدقيقة 0 إلى 59 وإلا رفض القيمة.
- الناتج قاموس ثابت: valid وhour وminute.
- المدخل نص حصرًا؛ وغير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا ساعة نظام.
"""

__all__ = ["TimeValidateError", "parse_time_string"]


class TimeValidateError(ValueError):
    """خطأ تحقق الوقت — الرسائل عربية للمستخدم."""


def parse_time_string(text):
    """يحلل نص الوقت ويعيد صلاحيته وقيمه.

    أمثلة:
    - "09:30" تعطي {"valid": True, "hour": 9, "minute": 30}.
    - "24:00" و"9:5" تعطيان valid بقيمة false.

    العقد: الصيغة صارمة برقمين لكل جزء؛ والمجال مفحوص.
    """
    if not isinstance(text, str):
        raise TimeValidateError("المدخل يجب أن يكون نصًا")
    parts = text.split(":")
    if len(parts) != 2:
        return {"valid": False, "hour": None, "minute": None}
    hh, mm = parts
    if len(hh) != 2 or len(mm) != 2:
        return {"valid": False, "hour": None, "minute": None}
    if not (hh.isdigit() and mm.isdigit()):
        return {"valid": False, "hour": None, "minute": None}
    hour = int(hh)
    minute = int(mm)
    if hour > 23 or minute > 59:
        return {"valid": False, "hour": None, "minute": None}
    return {"valid": True, "hour": hour, "minute": minute}
