# -*- coding: utf-8 -*-
"""veio_storage_speed_tier — تصنيف سرعة التخزين لنظام Veio.

تصنّف سرعة القراءة التسلسلية (MB/s) إلى شريحة عتاد مسماة، وتحدد
هل القرص يبلغ الحد الأدنى لتجربة SSD في واجهة Veio.

العقد:
1. storage_speed_tier(speed) تستقبل عددًا (int/float) غير سالب وتعيد اسم الشريحة:
   3500 فأعلى = "NVMe PCIe 4.0"؛ 1500 إلى 3499.9 = "NVMe PCIe 3.0"؛
   500 إلى 1499.9 = "SATA SSD"؛ 100 إلى 499.9 = "HDD 7200"؛
   40 إلى 99.9 = "HDD 5400"؛ أقل من 40 = "دون الحد الأدنى".
2. meets_baseline(speed, min_mb_s=500) تعيد True/False: هل السرعة تبلغ الحد الأدنى
   للشريحة SATA SSD افتراضيًا (يمكن تمرير حد مختلف غير سالب).
3. الحدود شاملة من الأسفل: القيمة الحدية تنتمي للشريحة الأعلى.
4. bool يُرفض رغم كونه int في بايثون؛ NaN وInfinity يُرفضان؛ السالب وغير العددي
   يُرفضان؛ كلها برسالة عربية عبر StorageSpeedTierError (فئة فرعية من ValueError).
5. الدوال نقية: لا حالة خارجية ولا طباعة.
"""

from __future__ import annotations

import math

__all__ = ["StorageSpeedTierError", "meets_baseline", "storage_speed_tier"]


class StorageSpeedTierError(ValueError):
    """خطأ في مدخلات تصنيف سرعة التخزين."""


def _validate(speed):
    if isinstance(speed, bool) or not isinstance(speed, (int, float)):
        raise StorageSpeedTierError("السرعة يجب أن تكون عددًا.")
    if isinstance(speed, float) and (math.isnan(speed) or math.isinf(speed)):
        raise StorageSpeedTierError("السرعة يجب أن تكون عددًا نهائيًا.")
    if speed < 0:
        raise StorageSpeedTierError("السرعة لا تقبل قيمًا سالبة.")


def storage_speed_tier(speed):
    """اسم شريحة العتاد المقابلة للسرعة بالـMB/s."""
    _validate(speed)
    if speed >= 3500:
        return "NVMe PCIe 4.0"
    if speed >= 1500:
        return "NVMe PCIe 3.0"
    if speed >= 500:
        return "SATA SSD"
    if speed >= 100:
        return "HDD 7200"
    if speed >= 40:
        return "HDD 5400"
    return "دون الحد الأدنى"


def meets_baseline(speed, min_mb_s=500):
    """هل السرعة تبلغ حدًا أدنى معينًا (افتراضيًا حد SATA SSD)."""
    _validate(speed)
    if isinstance(min_mb_s, bool) or not isinstance(min_mb_s, (int, float)):
        raise StorageSpeedTierError("الحد الأدنى يجب أن يكون عددًا.")
    if min_mb_s < 0:
        raise StorageSpeedTierError("الحد الأدنى لا يقبل قيمًا سالبة.")
    return speed >= min_mb_s
