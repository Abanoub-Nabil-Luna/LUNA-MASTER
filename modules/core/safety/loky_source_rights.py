# -*- coding: utf-8 -*-
"""LOKY-057 — مدير الحقوق والمصادر.

سجل مصادر صريح: كل مصدر برخصته وحقوق استخدامه المسموحة، وفحص صريح
قبل أي استخدام (اقتباس/تضمين/إعادة نشر). سياسات المجموعة معلنة:
تضمين دائم فقط برخص MIT/Apache/BSD، وGPL/AGPL مرجع قراءة فقط.
صفر شبكة: الفحص على السجل المُمرر وحده.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

# الرخص المسموحة للتضمين الدائم (سياسة المجموعة المعلنة)
EMBEDDABLE_LICENSES = {"MIT", "Apache-2.0", "BSD-3-Clause", "BSD-2-Clause"}
# الرخص المرجعية فقط: نقرأ ونتعلم، لا ننسخ كودًا منها
REFERENCE_ONLY_LICENSES = {"GPL-3.0", "GPL-2.0", "AGPL-3.0", "LGPL-3.0"}

USE_QUOTE = "quote"             # اقتباس قصير مع نسب المصدر
USE_EMBED = "embed"             # تضمين كود/محتوى دائم
USE_REDISTRIBUTE = "redistribute"  # إعادة نشر
USES = {USE_QUOTE, USE_EMBED, USE_REDISTRIBUTE}


@dataclass
class Source:
    """مصدر معرفي واحد برخصته وقيوده."""
    source_id: str
    title: str
    url: str = ""
    license: Optional[str] = None        # None = مصدر خاص بنا
    allowed_uses: List[str] = field(default_factory=list)
    notes: str = ""


class SourceRightsManager:
    """مدير الحقوق: تسجيل مصادر وفحص صلاحية استخدام قبل التنفيذ."""

    def __init__(self) -> None:
        self._sources: Dict[str, Source] = {}

    def register(self, source: Source) -> None:
        if source.source_id in self._sources:
            raise ValueError(f"مصدر مكرر: {source.source_id}")
        bad = set(source.allowed_uses) - USES
        if bad:
            raise ValueError(f"استخدامات غير معروفة: {sorted(bad)}. المعروفة: {sorted(USES)}")
        self._sources[source.source_id] = source

    def get(self, source_id: str) -> Source:
        if source_id not in self._sources:
            raise KeyError(f"مصدر غير مسجل: {source_id}")
        return self._sources[source_id]

    def check_use(self, source_id: str, use: str) -> Dict[str, object]:
        """فحص استخدام: مسموح / مرفوض بسبب صريح / يتطلب مراجعة."""
        if use not in USES:
            raise ValueError(f"نوع استخدام غير معروف: {use}")
        s = self.get(source_id)
        if s.license is None:
            if use in s.allowed_uses or not s.allowed_uses:
                return {"allowed": True, "reason": "مصدر خاص بنا بلا قيود مسجلة"}
            return {"allowed": False, "reason": f"الاستخدام {use} غير مسموح لمصدر خاص"}
        if s.license in EMBEDDABLE_LICENSES:
            return {"allowed": True, "reason": f"رخصة {s.license} مسموحة للتضمين والاقتباس"}
        if s.license in REFERENCE_ONLY_LICENSES:
            return {
                "allowed": use == USE_QUOTE,
                "reason": f"رخصة {s.license} مرجعية فقط: اقتباس قصير مع نسب المصدر فقط، لا تضمين",
            }
        return {
            "allowed": False,
            "reason": f"رخصة غير مصنفة ({s.license}): تحتاج قرارًا صريحًا من المالك قبل أي استخدام",
        }

    def embeddable_sources(self) -> List[str]:
        """المصادر المسموح تضمينها دائمًا (لأتمتة فحص الرخص عند الإصدار)."""
        return sorted(
            sid for sid, s in self._sources.items()
            if s.license in EMBEDDABLE_LICENSES
        )

    def unclassified(self) -> List[str]:
        """مصادر برخصة غير مصنفة: تحتاج قرار مالك قبل أي تضمين."""
        return sorted(
            sid for sid, s in self._sources.items()
            if s.license is not None
            and s.license not in EMBEDDABLE_LICENSES
            and s.license not in REFERENCE_ONLY_LICENSES
        )

    def audit(self) -> Dict[str, object]:
        """تدقيق شامل: أعداد حسب التصنيف + المصادر الخطرة."""
        by_license: Dict[str, int] = {}
        for s in self._sources.values():
            key = s.license or "proprietary"
            by_license[key] = by_license.get(key, 0) + 1
        return {
            "total": len(self._sources),
            "by_license": by_license,
            "embeddable": self.embeddable_sources(),
            "reference_only": sorted(
                sid for sid, s in self._sources.items()
                if s.license in REFERENCE_ONLY_LICENSES
            ),
            "unclassified": self.unclassified(),
        }
