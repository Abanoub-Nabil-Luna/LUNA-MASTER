# -*- coding: utf-8 -*-
"""وحدة VEIO — وسم سرعة الإيقاع (veio_tempo_label).

يترجم نبضات الدقيقة إلى وسم إيقاع عربي ثابت، حتميًا.

العقد:
- الأوسمة الأربعة حصرًا: بطيء ومعتدل وسريع وسريع جدًا.
- الحدود: أقل من 80 بطيئًا، 80-119 معتدلًا، 120-159 سريعًا،
  160 فأكثر سريعًا جدًا.
- السرعة عدد صحيح موجب؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا صوت فعلي.
"""

__all__ = ["TempoLabelError", "TEMPO_LABELS", "tempo_label"]

TEMPO_LABELS = ("بطيء", "معتدل", "سريع", "سريع جدًا")


class TempoLabelError(ValueError):
    """خطأ وسم الإيقاع — الرسائل عربية للمستخدم."""


def tempo_label(bpm):
    """يعيد وسم الإيقاع العربي لعدد نبضات في الدقيقة.

    أمثلة:
    - 60 تعطي "بطيء"، و100 تعطي "معتدل"، و140 تعطي "سريع"،
      و200 تعطي "سريع جدًا".

    العقد: النتيجة من الأوسمة الأربعة حصرًا؛ والصفر والسالب مرفوضان.
    """
    if isinstance(bpm, bool) or not isinstance(bpm, int):
        raise TempoLabelError("السرعة يجب أن تكون عددًا صحيحًا")
    if bpm <= 0:
        raise TempoLabelError("السرعة يجب أن تكون موجبة")
    if bpm < 80:
        return TEMPO_LABELS[0]
    if bpm < 120:
        return TEMPO_LABELS[1]
    if bpm < 160:
        return TEMPO_LABELS[2]
    return TEMPO_LABELS[3]
