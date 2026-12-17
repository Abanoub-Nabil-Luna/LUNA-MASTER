# -*- coding: utf-8 -*-
"""نموذج محاكي القرار (النظام 39) — حساب سيناريوهات خالص قبل التنفيذ.

محاكي القرار يجرب بدائل قبل تطبيقها؛ هذا النموذج يقيّم بديلًا ضد
سياق الموارد والقواعد: تكلفة، مخاطر، شروط تفعيل — ويعيد قرارًا
مبررًا بالأسباب، حتميًا وبلا I/O وبلا ساعة.

العقد:
- بديل: {id, cost, risk, requires}: requires قائمة شروط مطلوبة.
- سياق: {available: {...}, rules: [...]}: القواعد تمنع معرفات البدائل.
- القرار: allow (كل الشروط متاحة وغير ممنوع) / defer (تكلفة أعلى من الميزانية) / deny (شرط غائب أو ممنوع).
- الأسباب بترتيب أولوية: ممنوع > شرط غائب > تجاوز ميزانية.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

__all__ = ["DecisionError", "Decision", "evaluate_option", "rank_options"]


class DecisionError(ValueError):
    """بديل أو سياق غير صالح — فشل مبكر برسالة عربية."""


@dataclass(frozen=True)
class Decision:
    """قرار مبرر: الحالة + أسباب بترتيب أولوية."""

    option_id: str
    outcome: str
    reasons: tuple
    cost: float

    def to_dict(self) -> dict:
        return {"option_id": self.option_id, "outcome": self.outcome,
                "reasons": list(self.reasons), "cost": self.cost}


def _validate_option(option: Mapping) -> tuple:
    option_id = str(option.get("id", "")).strip()
    if not option_id:
        raise DecisionError("بديل بلا معرف")
    cost = option.get("cost")
    if not isinstance(cost, (int, float)) or isinstance(cost, bool) or cost < 0:
        raise DecisionError(f"بديل {option_id}: تكلفة غير رقمية موجبة: {cost!r}")
    requires = option.get("requires", [])
    if not isinstance(requires, (list, tuple)) or any(not isinstance(r, str) for r in requires):
        raise DecisionError(f"بديل {option_id}: requires قائمة نصوص")
    risk = str(option.get("risk", "low")).strip().lower()
    if risk not in ("low", "medium", "high"):
        raise DecisionError(f"بديل {option_id}: مستوى مخاطرة غير معروف: {risk!r}")
    return (option_id, float(cost), tuple(requires), risk)


def evaluate_option(option: Mapping, context: Mapping) -> Decision:
    """يقيّم بديلًا واحدًا ضد سياق — القرار مبرر بأسباب مرتبة."""
    option_id, cost, requires, risk = _validate_option(option)
    if not isinstance(context, Mapping):
        raise DecisionError("سياق غير صالح")
    available = context.get("available")
    if not isinstance(available, Mapping):
        raise DecisionError("سياق بلا موارد متاحة")
    rules = context.get("rules", [])
    if not isinstance(rules, (list, tuple)):
        raise DecisionError("قواعد السياق ليست قائمة")

    reasons: list = []
    blocked_ids = {str(rule) for rule in rules if str(rule).strip()}
    if option_id in blocked_ids:
        reasons.append(f"ممنوع بقاعدة: {option_id}")
    missing = [req for req in requires if req not in available]
    if missing:
        reasons.append("شروط غائبة: " + "، ".join(sorted(missing)))
    budget = context.get("budget")
    if isinstance(budget, (int, float)) and not isinstance(budget, bool) and cost > budget:
        reasons.append(f"تكلفة {cost} تتجاوز الميزانية {budget}")

    if any(r.startswith("ممنوع") for r in reasons) or missing:
        outcome = "deny"
    elif reasons:
        outcome = "defer"
    else:
        outcome = "allow"
    return Decision(option_id=option_id, outcome=outcome,
                    reasons=tuple(reasons), cost=cost)


def rank_options(options: Iterable, context: Mapping) -> list:
    """يرتب القرارات: allow أولًا ثم defer ثم deny، والتكلفة تصاعديًا داخل الفئة."""
    decisions = [evaluate_option(option, context) for option in options]
    order = {"allow": 0, "defer": 1, "deny": 2}
    ids = [decision.option_id for decision in decisions]
    if len(ids) != len(set(ids)):
        raise DecisionError("معرفات بدائل مكررة")
    return sorted(decisions, key=lambda d: (order[d.outcome], d.cost, d.option_id))
