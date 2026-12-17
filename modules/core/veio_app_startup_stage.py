# -*- coding: utf-8 -*-
"""وحدة VEIO — مرحلة إقلاع التطبيق (veio_app_startup_stage).

يعيد اسم مرحلة الإقلاع من رقمها من صفر إلى أربعة، حتميًا.

العقد:
- خمس مراحل حصرًا بالترتيب: التهيئة ثم تحميل الإعدادات ثم
  فتح قاعدة البيانات ثم الواجهة ثم جاهز.
- خارج المدى أو غير عدد صحيح مرفوض برسالة عربية.
- الأسماء نصوص عربية بلا محارف تحكم.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا إقلاع فعلي.
"""

__all__ = ["StartupStageError", "STARTUP_STAGES", "startup_stage_name", "STARTUP_STAGES_COUNT"]

STARTUP_STAGES_COUNT = 5

STARTUP_STAGES = (
    "التهيئة", "تحميل الإعدادات", "فتح قاعدة البيانات", "الواجهة", "جاهز",
)


class StartupStageError(ValueError):
    """خطأ مرحلة الإقلاع — الرسائل عربية للمستخدم."""


def startup_stage_name(step):
    """يعيد اسم مرحلة الإقلاع للرقم من صفر إلى أربعة.

    أمثلة:
    - 0 تعطي "التهيئة"، و4 تعطي "جاهز".

    العقد: النتيجة من STARTUP_STAGES حصرًا؛ وخارج المدى مرفوض.
    """
    if isinstance(step, bool) or not isinstance(step, int):
        raise StartupStageError("رقم المرحلة يجب أن يكون عددًا صحيحًا")
    if step < 0 or step >= STARTUP_STAGES_COUNT:
        raise StartupStageError("رقم المرحلة خارج المدى من صفر إلى أربعة")
    return STARTUP_STAGES[step]
