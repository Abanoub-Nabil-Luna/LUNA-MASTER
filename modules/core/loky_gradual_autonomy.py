# -*- coding: utf-8 -*-
"""LOKY-092 — الاستقلال التدريجي.

محرك مستويات استقلال صريح (0..4) على مقياس من "كل شيء بموافقتك" إلى
"تنفيذ عادي موثق". يصنف الأفعال بالخطر، ويقوله: خطر أعلى من مستوى
الفعل الحالي = إذن مطلوب. الترقية تعتمد على سجل موثوق (نجوم متتالية
بلا تجاوز) وليس على مزاج. لا ينفذ شيئًا: يقرر فقط من يتخذ القرار.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

LEVELS = {
    0: "كل فعل بموافقتك الصريحة",
    1: "القراءة والفحص فقط تلقائيًا، أي تعديل بموافقتك",
    2: "تعديلات قابلة للتراجع تلقائيًا، الخطرة بموافقتك",
    3: "معظم الأفعال تلقائيًا، النظامي/الحساس بموافقتك",
    4: "تنفيذ عادي موثق بالكامل، مع إيقاف عند أي شك",
}

# تصنيف خطر افتراضي للأنماط الشائعة (يمكن للمتصل إضافة أنماطه)
DEFAULT_RISK = {
    "read": 0,
    "search": 0,
    "write_own_data": 1,
    "modify_file": 2,
    "install": 3,
    "network_send": 3,
    "delete": 3,
    "system_setting": 3,
    "execute_program": 4,
    "irreversible_destructive": 4,
}


@dataclass
class AutonomyState:
    """حالة الاستقلال الحالية وسجل الحصيلة."""
    level: int = 0
    streak_ok: int = 0
    recent_violations: int = 0
    history: List[Dict[str, object]] = field(default_factory=list)


class GradualAutonomy:
    """محرك الاستقلال التدريجي: قرار الصلاحية + ترقية/خفض بأسباب."""

    PROMOTE_STREAK = 10          # نجاحات متتالية مطلوبة للترقية
    DEMOTE_VIOLATIONS = 1        # تجاوز واحد يخفض مستوى فورًا

    def __init__(self, risk_map: Optional[Dict[str, int]] = None) -> None:
        self.risk = dict(DEFAULT_RISK)
        if risk_map:
            for k, v in risk_map.items():
                if not 0 <= v <= 4:
                    raise ValueError(f"خطر خارج النطاق 0..4: {k}={v}")
            self.risk.update(risk_map)
        self.state = AutonomyState()

    def describe(self, level: Optional[int] = None) -> str:
        lv = self.state.level if level is None else level
        return f"المستوى {lv}: {LEVELS[lv]}"

    def authorize(self, action_type: str) -> Dict[str, object]:
        """قرار لفعل واحد: تلقائي / يحتاج إذنك / مرفوض من الأساس."""
        if action_type not in self.risk:
            raise ValueError(f"نمط فعل غير مصنف: {action_type}. صنّفه أولًا")
        risk = self.risk[action_type]
        # القاعدة الصريحة: الخطر 4 (غير قابل للتراجع) يحتاج إذنًا حتى المستوى 4،
        # إلا لو كان المستوى 4 والمتصل مصرح بذلك في الخريطة بقيمة 4 مع علامة موافقة سابقة.
        if risk >= 4:
            needs = True
        else:
            needs = risk > self.state.level
        rec = {
            "action": action_type, "risk": risk, "level": self.state.level,
            "decision": "needs_approval" if needs else "auto",
        }
        self.state.history.append(rec)
        return rec

    def record_result(self, action_type: str, ok: bool, violation: bool = False) -> Dict[str, object]:
        """تسجيل حصيلة فعل: نجاح يبني الثقة، تجاوز يخفض فورًا."""
        if violation:
            self.state.recent_violations += 1
            self.state.streak_ok = 0
            old = self.state.level
            if self.state.level > 0:
                self.state.level -= 1
            return {"event": "demoted", "from": old, "to": self.state.level}
        if ok:
            self.state.streak_ok += 1
            if self.state.streak_ok >= self.PROMOTE_STREAK and self.state.level < 4:
                self.state.level += 1
                self.state.streak_ok = 0
                return {"event": "promoted", "to": self.state.level}
            return {"event": "acknowledged", "streak": self.state.streak_ok}
        self.state.streak_ok = 0
        return {"event": "failure_noted", "streak": 0}

    def set_level(self, level: int, reason: str) -> None:
        """ضبط يدوي بموافقة صريحة، بسبب موثق."""
        if not 0 <= level <= 4:
            raise ValueError("المستوى بين 0 و4 فقط")
        if not reason.strip():
            raise ValueError("الضبط اليدوي يتطلب سببًا موثقًا")
        self.state.level = level
        self.state.streak_ok = 0
        self.state.history.append({"action": "manual_set", "level": level, "reason": reason})
