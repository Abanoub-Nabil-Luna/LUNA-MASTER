# -*- coding: utf-8 -*-
"""وحدة VEIO — تحويل وحدات الحرارة (veio_temp_unit_convert).

يحوّل بين مئوية وفهرنهايت بقواعد ثابتة مع تقريب لمنزلتين —
أرقام خالصة.

العقد:
- الاتجاهان "c_to_f" و"f_to_c" حرفيًا؛ وغيرهما مرفوض برسالة
  عربية.
- الصيغ: فهرنهايت = مئوية × 9 ÷ 5 + 32؛ ومئوية = (فهرنهايت -
  32) × 5 ÷ 9؛ والتقريب لمنزلتين.
- القيمة عدد حقيقي غير منطقي؛ وغير ذلك مرفوض.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["TempConvertError", "DIRECTIONS", "convert_temp"]


class TempConvertError(ValueError):
    """خطأ تحويل الحرارة — الرسائل عربية للمستخدم."""


DIRECTIONS = ("c_to_f", "f_to_c")


def _require_number(value, name: str) -> None:
    """يفرض عددًا حقيقيًا غير منطقي."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TempConvertError(name + " يجب أن يكون عددًا، ووصل: " + type(value).__name__)


def convert_temp(value: float, direction: str) -> float:
    """يحوّل درجة حرارة بين المئوية والفهرنهايت.

    أمثلة:
    - (100, "c_to_f") تعطي 212.0، و(32, "f_to_c") تعطي 0.0.

    العقد: الاتجاهان المسميان حصرًا؛ والتقريب لمنزلتين دائمًا.
    """
    _require_number(value, "الدرجة")
    if direction not in DIRECTIONS:
        raise TempConvertError("الاتجاه يجب أن يكون c_to_f أو f_to_c")
    if direction == "c_to_f":
        return round(value * 9 / 5 + 32, 2)
    return round((value - 32) * 5 / 9, 2)
