# -*- coding: utf-8 -*-
"""LOKY-067 — منشئ الأتمتة المرئي (القلب المنطقي الخالص).

نموذج خطة أتمتة صريح: خطوات (فعل + معاملات + ترتيب)، مشغّلات
(حدث/وقت/يدوي)، وتحقق صريح قبل التشغيل: لا خطوات تُشير لخطوات غير
موجودة، لا حلقات، لا أوامر غير مسجلة في قائمة الفعل المسموحة.
التشغيل نفسه عبر منفّذ محقون (المتصل يقرر التنفيذ الفعلي)، ووضع
dry-run جاهز. محرر الواجهة المرئية طبقة منفصلة ليست هنا.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

TRIGGER_MANUAL = "manual"
TRIGGER_EVENT = "event"
TRIGGER_SCHEDULE = "schedule"
TRIGGERS = {TRIGGER_MANUAL, TRIGGER_EVENT, TRIGGER_SCHEDULE}


@dataclass
class AutomationStep:
    """خطوة أتمتة واحدة: فعل مسموح + معاملات + الخطوة التالية (اختياري)."""
    step_id: str
    action: str
    params: Dict[str, str] = field(default_factory=dict)
    next_step: Optional[str] = None   # None = نهاية الخطة


@dataclass
class AutomationPlan:
    """خطة أتمتة كاملة."""
    plan_id: str
    name: str
    trigger: str = TRIGGER_MANUAL
    event_name: Optional[str] = None
    steps: List[AutomationStep] = field(default_factory=list)


class AutomationPlanner:
    """مخطط الأتمتة: بناء + تحقق صارم + تشغيل محقون + dry-run."""

    def __init__(self, allowed_actions: Dict[str, Callable[[Dict[str, str]], str]]) -> None:
        """allowed_actions: الفعل → منفّذه المحقون. أي فعل خارجها = خطة مرفوضة."""
        if not allowed_actions:
            raise ValueError("لا أفعال مسموحة: قائمة فارغة تعني لا أتمتة إطلاقًا")
        self._actions = allowed_actions
        self._plans: Dict[str, AutomationPlan] = {}

    def create_plan(self, plan: AutomationPlan) -> AutomationPlan:
        """حفظ خطة بعد تحقق صارم. فشل التحقق = رفض صريح بالسبب."""
        errors = self.validate(plan)
        if errors:
            raise ValueError("خطة غير صالحة: " + "؛ ".join(errors))
        if plan.plan_id in self._plans:
            raise ValueError(f"معرّف خطة مكرر: {plan.plan_id}")
        if plan.trigger not in TRIGGERS:
            raise ValueError(f"مشغّل غير معروف: {plan.trigger}")
        if plan.trigger == TRIGGER_EVENT and not plan.event_name:
            raise ValueError("مشغّل حدث يتطلب اسم الحدث")
        self._plans[plan.plan_id] = plan
        return plan

    def validate(self, plan: AutomationPlan) -> List[str]:
        """فحص خطة وسرد كل أخطائها (لا أول خطأ فقط)."""
        errors: List[str] = []
        if not plan.steps:
            errors.append("الخطة بلا خطوات")
            return errors
        ids = [s.step_id for s in plan.steps]
        if len(ids) != len(set(ids)):
            errors.append("توجد معرفات خطوات مكررة")
        id_set = set(ids)
        for s in plan.steps:
            if s.action not in self._actions:
                errors.append(f"فعل غير مسموح في الخطوة {s.step_id}: {s.action}")
            if s.next_step is not None and s.next_step not in id_set:
                errors.append(f"الخطوة {s.step_id} تشير لخطوة غير موجودة: {s.next_step}")
        # كشف الحلقات: امشِ من كل بداية
        by_id = {s.step_id: s for s in plan.steps}
        for start in ids:
            seen: set = set()
            cur: Optional[str] = start
            while cur is not None:
                if cur in seen:
                    errors.append(f"حلقة في الخطة تمر بالخطوة {cur}")
                    break
                seen.add(cur)
                nxt = by_id.get(cur)
                cur = nxt.next_step if nxt else None
        # إزالة التكرار في رسائل الحلقات
        return list(dict.fromkeys(errors))

    def dry_run(self, plan_id: str) -> List[Dict[str, object]]:
        """محاكاة تنفيذ بلا أي أثر: تسلسل الخطوات التي ستُنفذ."""
        plan = self._get(plan_id)
        seq: List[Dict[str, object]] = []
        cur: Optional[str] = plan.steps[0].step_id if plan.steps else None
        by_id = {s.step_id: s for s in plan.steps}
        guard = 0
        while cur is not None and guard <= len(plan.steps):
            s = by_id[cur]
            seq.append({"step": cur, "action": s.action, "params": dict(s.params)})
            cur = s.next_step
            guard += 1
        return seq

    def execute(self, plan_id: str) -> List[Dict[str, object]]:
        """تنفيذ فعلي عبر المنفذين المحقونين، مع إيقاف عند أول فشل وسببه."""
        plan = self._get(plan_id)
        results: List[Dict[str, object]] = []
        cur: Optional[str] = plan.steps[0].step_id if plan.steps else None
        by_id = {s.step_id: s for s in plan.steps}
        guard = 0
        while cur is not None and guard <= len(plan.steps):
            s = by_id[cur]
            try:
                out = self._actions[s.action](s.params)
                results.append({"step": cur, "ok": True, "output": out})
            except Exception as e:   # noqa: BLE001 — فشل موثق يوقف الخطة
                results.append({"step": cur, "ok": False, "error": f"{type(e).__name__}: {e}"})
                break
            cur = s.next_step
            guard += 1
        return results

    def list_plans(self) -> List[str]:
        return sorted(self._plans)

    def build_and_preview(self, spec: Dict) -> Dict[str, object]:
        """منشئ سير عمل: مواصفة JSON → خطة → تحقق → معاينة قبل التنفيذ.

        المواصفة: {plan_id, name, trigger, event_name?, steps:
        [{step_id, action, params?, next_step?}]}. الإخراج إما preview
        (تسلسل الخطوات التي ستُنفذ) أو errors صريحة — لا يبني ولا ينفذ
        شيئًا عند فشل التحقق.
        """
        if not isinstance(spec, dict):
            return {"ok": False, "errors": ["المواصفة يجب أن تكون كائن JSON."], "preview": []}
        plan_id = str(spec.get("plan_id") or "").strip()
        name = str(spec.get("name") or "").strip()
        errors: List[str] = []
        if not plan_id or len(plan_id) > 100:
            errors.append("plan_id مطلوب (حتى 100 حرف).")
        if not name or len(name) > 150:
            errors.append("name مطلوب (حتى 150 حرف).")
        raw_steps = spec.get("steps")
        if not isinstance(raw_steps, list) or not raw_steps:
            errors.append("steps مطلوبة كقائمة غير فارغة.")
            raw_steps = []
        steps: List[AutomationStep] = []
        for index, raw in enumerate(raw_steps, 1):
            if not isinstance(raw, dict):
                errors.append(f"الخطوة {index} يجب أن تكون كائنًا.")
                continue
            params = raw.get("params") or {}
            if not isinstance(params, dict) or not all(
                    isinstance(k, str) and isinstance(v, str) for k, v in params.items()):
                errors.append(f"معاملات الخطوة {raw.get('step_id', index)} يجب أن تكون نصية.")
                params = {}
            steps.append(AutomationStep(
                step_id=str(raw.get("step_id") or f"step_{index}"),
                action=str(raw.get("action") or ""),
                params=dict(params),
                next_step=(str(raw["next_step"]) if raw.get("next_step") is not None else None),
            ))
        trigger = str(spec.get("trigger") or TRIGGER_MANUAL)
        event_name = spec.get("event_name")
        if errors:
            return {"ok": False, "errors": errors, "preview": []}
        plan = AutomationPlan(
            plan_id=plan_id, name=name, trigger=trigger,
            event_name=(str(event_name) if event_name is not None else None),
            steps=steps,
        )
        errors = self.validate(plan)
        if trigger not in TRIGGERS:
            errors.append(f"مشغّل غير معروف: {trigger}")
        if trigger == TRIGGER_EVENT and not plan.event_name:
            errors.append("مشغّل حدث يتطلب اسم الحدث")
        if errors:
            return {"ok": False, "errors": errors, "preview": []}
        return {"ok": True, "errors": [], "plan_id": plan.plan_id,
                "name": plan.name, "trigger": plan.trigger,
                "preview": self.dry_run_on(plan)}

    def dry_run_on(self, plan: AutomationPlan) -> List[Dict[str, object]]:
        """معاينة خطة غير محفوظة بعد — نفس منطق dry_run لكن على الكائن مباشرة."""
        seq: List[Dict[str, object]] = []
        cur: Optional[str] = plan.steps[0].step_id if plan.steps else None
        by_id = {s.step_id: s for s in plan.steps}
        guard = 0
        while cur is not None and guard <= len(plan.steps):
            s = by_id[cur]
            seq.append({"step": cur, "action": s.action, "params": dict(s.params)})
            cur = s.next_step
            guard += 1
        return seq

    def _get(self, plan_id: str) -> AutomationPlan:
        if plan_id not in self._plans:
            raise KeyError(f"خطة غير موجودة: {plan_id}")
        return self._plans[plan_id]
