# -*- coding: utf-8 -*-
"""LOKY-039/023 — محاكي القرارات والمحاكاة الرقمية: نظام واحد لا محاكاتان.

مقارنة سيناريوهات القرار بعددية صافية بلا اعتماديات ثقيلة ولا نموذج ولا شبكة:
قيمة متوقعة، انحراف معياري، أفضل/أسوأ حالة، احتمال الخسارة نسبةً إلى الكلفة،
وأعلام مخاطر نصية من محرك الإدراك الموجود (predict_risks) بلا إعادة تنفيذ.
المخرجات تميّز دائمًا بين الحسابي المؤكد والاستنتاج التقديري.
"""
from __future__ import annotations

import math
from typing import Any

try:
    from agents.loky_cognition import predict_risks
except ImportError:  # مسار الاختبارات والخدمات: modules/core على المسار مباشرة
    from loky_cognition import predict_risks


_PROB_TOLERANCE = 1e-6


class DecisionSimulatorError(ValueError):
    """مواصفة سيناريو غير صالحة — رسالة عربية صريحة بلا كتم."""


def _finite(value: Any, label: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise DecisionSimulatorError(f"{label} لازم يكون رقمًا حقيقيًا.") from None
    if not math.isfinite(number):
        raise DecisionSimulatorError(f"{label} لازم يكون رقمًا محدودًا (لا NaN ولا لانهاية).")
    return number


class DecisionSimulator:
    """مقارنة سيناريوهات قرار بمحاكاة عددية حتمية — نفس النظام لـ039 و023."""

    def __init__(self) -> None:
        self._scenarios: dict[str, dict[str, Any]] = {}

    def add_scenario(self, name: str, outcomes: list[dict[str, Any]],
                     cost: Any = 0.0, notes: str = "") -> dict[str, Any]:
        name = str(name or "").strip()
        if not name:
            raise DecisionSimulatorError("اسم السيناريو مطلوب.")
        if not isinstance(outcomes, list) or not outcomes:
            raise DecisionSimulatorError("السيناريو يحتاج نتيجة محتملة واحدة على الأقل.")
        clean = []
        for i, raw in enumerate(outcomes, 1):
            if not isinstance(raw, dict):
                raise DecisionSimulatorError(f"النتيجة رقم {i} لازم تكون كائنًا فيه value و probability.")
            value = _finite(raw.get("value"), f"قيمة النتيجة رقم {i}")
            probability = _finite(raw.get("probability"), f"احتمال النتيجة رقم {i}")
            if not 0.0 <= probability <= 1.0:
                raise DecisionSimulatorError(f"احتمال النتيجة رقم {i} خارج [0, 1].")
            label = str(raw.get("label") or f"نتيجة {i}").strip() or f"نتيجة {i}"
            clean.append({"value": value, "probability": probability, "label": label})
        total = math.fsum(o["probability"] for o in clean)
        if abs(total - 1.0) > 1e-4:
            raise DecisionSimulatorError(
                f"مجموع الاحتمالات {total:.4f} لا يساوي 1 — الاحتمالات لا تُطبَّع صامتًا.")
        self._scenarios[name] = {
            "name": name,
            "outcomes": clean,
            "cost": _finite(cost, "الكلفة"),
            "notes": str(notes or "").strip(),
        }
        return {"status": "ok", "name": name, "outcomes": len(clean)}

    def remove_scenario(self, name: str) -> dict[str, Any]:
        name = str(name or "").strip()
        if name in self._scenarios:
            del self._scenarios[name]
            return {"status": "ok", "removed": name}
        return {"status": "no_match"}

    def list_scenarios(self) -> list[str]:
        return list(self._scenarios)

    def simulate(self) -> dict[str, Any]:
        """محاكاة مقارنة كاملة: لكل سيناريو إحصاء صافٍ، ثم ترتيب وتوصية صادقة الحدود."""
        if len(self._scenarios) < 2:
            raise DecisionSimulatorError(
                "المقارنة تحتاج سيناريوهين على الأقل — سيناريو واحد لا توجد له مقارنة.")
        rows = []
        for scenario in self._scenarios.values():
            rows.append(self._simulate_one(scenario))
        ranking = sorted(rows, key=lambda r: (-r["expected_value"], r["risk_of_loss"]))
        best = ranking[0]
        second = ranking[1]
        margin = round(best["expected_value"] - second["expected_value"], 6)
        if margin <= 0 and best["risk_of_loss"] > second["risk_of_loss"]:
            leader, margin_note = second, "التعادل في القيمة المتوقعة حُسم بانخفاض خطر الخسارة."
        else:
            leader = best
            margin_note = ("الفارق ضئيل: القرار حساس لصحة التقديرات، مش لأفضلية رقمية قاطعة."
                           if abs(margin) < 1e-9 else "")
        return {
            "scenarios": rows,
            "ranking": [r["name"] for r in ranking],
            "recommended": leader["name"],
            "expected_value_margin": margin,
            "recommendation_note": (
                f"التوصية تقديرية مبنية على التقديرات المُدخلة فقط، وهي {leader['name']}. "
                + margin_note).strip(),
        }

    def _simulate_one(self, scenario: dict[str, Any]) -> dict[str, Any]:
        outcomes = scenario["outcomes"]
        ev = math.fsum(o["probability"] * o["value"] for o in outcomes)
        variance = math.fsum(o["probability"] * (o["value"] - ev) ** 2 for o in outcomes)
        std = math.sqrt(variance)
        cost = scenario["cost"]
        best_outcome = max(outcomes, key=lambda o: o["value"])
        worst_outcome = min(outcomes, key=lambda o: o["value"])
        p_loss = math.fsum(o["probability"] for o in outcomes if o["value"] < cost)
        risks = predict_risks(scenario["notes"]) if scenario["notes"] else []
        return {
            "name": scenario["name"],
            "expected_value": round(ev, 6),
            "std_dev": round(std, 6),
            "best_case": {"label": best_outcome["label"], "value": best_outcome["value"]},
            "worst_case": {"label": worst_outcome["label"], "value": worst_outcome["value"]},
            "cost": cost,
            "risk_of_loss": round(p_loss, 6),
            "risk_flags": list(risks),
            "basis": "حساب صافٍ من الاحتمالات والقيم المُدخلة — التقدير مسؤولية مُدخلها.",
        }


__all__ = ["DecisionSimulator", "DecisionSimulatorError"]
