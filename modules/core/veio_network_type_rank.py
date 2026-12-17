# -*- coding: utf-8 -*-
"""وحدة VEIO — رتبة استقرار نوع الشبكة (veio_network_type_rank).

يرتب أنواع الشبكات من الأكثر استقرارًا إلى الأقل برقم ثابت، حتميًا.

العقد:
- الأنواع الأربعة حصرًا: ethernet وwifi وhotspot وcellular.
- الرتب: 0 للأثبت ثم تتزايد مع تذبذب الاتصال.
- النوع غير المعروف مرفوض برسالة عربية لا رتبة افتراضية.
- المدخل نص بالحروف الصغيرة حصرًا.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة فعلية.
"""

__all__ = ["NetworkRankError", "NETWORK_TYPES", "network_rank"]

NETWORK_TYPES = ("ethernet", "wifi", "hotspot", "cellular")


class NetworkRankError(ValueError):
    """خطأ رتبة الشبكة — الرسائل عربية للمستخدم."""


def network_rank(net_type):
    """يعيد رتبة الاستقرار للنوع من صفر إلى ثلاثة.

    أمثلة:
    - "ethernet" تعطي 0، و"cellular" تعطي 3.

    العقد: النتيجة فهرس صحيح في NETWORK_TYPES حصرًا؛ والمجهول مرفوض.
    """
    if not isinstance(net_type, str):
        raise NetworkRankError("نوع الشبكة يجب أن يكون نصًا")
    if net_type not in NETWORK_TYPES:
        raise NetworkRankError("نوع الشبكة غير معروف: " + net_type)
    return NETWORK_TYPES.index(net_type)
