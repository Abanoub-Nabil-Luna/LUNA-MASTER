# -*- coding: utf-8 -*-
"""تجميع قمامة مرفقات يتيمة (محلي صرف).

مرفق يتيم = ملف على الخادم بلا إشارة رسالة تشير إليه، أو
إشارة لملف غير موجود. هذه الوحدة تحسب القرار (قوائم حذف
مرشحة آمنة) من قائمتين مُمررتين — بلا لمس قرص فعلي هنا.
"""

from __future__ import annotations

from dataclasses import dataclass, field

_MIN_AGE_SECONDS = 3600.0  # يتيم حديث لا يُحذف فورًا (مهلة أمان)


@dataclass
class GcOutcome:
    """نتيجة GC: مرشحو الحذف، الإشارات الميتة، المحفوظ."""

    orphans: list[str] = field(default_factory=list)
    dangling_refs: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)

    @property
    def deletable(self) -> list[str]:
        return self.orphans


def collect_garbage(
    files: dict[str, float],      # file_id -> وقت الإنشاء (ثوانٍ)
    referenced: set[str],         # الملفات المشار إليها من رسائل حية
    now: float,
    min_age_seconds: float = _MIN_AGE_SECONDS,
) -> GcOutcome:
    """قرار تنظيف: يتيم = موجود وغير مشار إليه وتجاوز مهلة الأمان.

    الإشارة الميتة = مشار إليها لكنها غير موجودة (يُبلّغ عنها
    ولا تُحذف شيوعًا — تحتاج قرارًا آخر).
    """
    if min_age_seconds < 0:
        raise ValueError("مهلة أمان سالبة")
    out = GcOutcome()
    for fid, created in files.items():
        if fid in referenced:
            out.kept.append(fid)
        elif (now - created) >= min_age_seconds:
            out.orphans.append(fid)
        else:
            out.kept.append(fid)  # يتيم حديث: مهلة أمان
    out.dangling_refs = sorted(referenced - set(files))
    out.orphans.sort()
    return out


def freed_bytes_estimate(orphans: list[str], sizes: dict[str, int]) -> int:
    """تقدير الحجم المحرر: الموجود في الأحجام فقط."""
    total = 0
    for fid in orphans:
        size = sizes.get(fid)
        if size is not None:
            if size < 0:
                raise ValueError("حجم سالب للملف " + fid)
            total += size
    return total
