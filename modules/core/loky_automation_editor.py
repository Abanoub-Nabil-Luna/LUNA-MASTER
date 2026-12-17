# -*- coding: utf-8 -*-
"""محرر خطط الأتمتة (النظام 18) — نموذج تحرير وتحقق خالص.

الأتمتات تُعرَّف JSON ثم تتحقق قبل أن تلمس المنفذ الحي؛ هذا المحرر
يملك نموذج الخطة: خطوات، مشغلات، حواجز أمان، وتحقق كامل يُعيد
المشاكل نصيًا — والمخطط round-trip: نفس الخطة تخرج كما دخلت.

العقد:
- الخطة: {plan_id, trigger{kind,params}, steps[], guards[]}.
- المشغل: schedule | file_watch | manual — بأزواج params مثبتة.
- الخطوة: {step_id, action, params, on_error: stop|continue}.
- الحاجز guard: max_steps, dry_run_only, require_confirmation.
- التحقق خالص؛ لا I/O ولا ساعة — الجدولة الحية فوق النموذج.
"""
from __future__ import annotations

import json
from typing import Any, Mapping

__all__ = [
    "TRIGGER_KINDS",
    "ACTION_KINDS",
    "PlanError",
    "validate_plan",
    "normalize_plan",
    "to_json",
    "from_json",
    "plan_summary",
]

TRIGGER_KINDS = ("schedule", "file_watch", "manual")
ACTION_KINDS = ("notify", "write_file", "run_tool", "wait", "read_state")
ON_ERROR = ("stop", "continue")
GUARD_KEYS = ("max_steps", "dry_run_only", "require_confirmation")


class PlanError(ValueError):
    """خطة غير صالحة — مشاكل نصية لا استثناءات صامتة."""


def _validate_trigger(trigger: Any, problems: list) -> dict | None:
    if not isinstance(trigger, Mapping):
        problems.append("trigger ليس Mapping")
        return None
    kind = str(trigger.get("kind", "")).strip()
    if kind not in TRIGGER_KINDS:
        problems.append(f"نوع مشغل غير معروف: {kind!r}")
        return None
    params = trigger.get("params", {})
    if not isinstance(params, Mapping):
        problems.append("trigger.params ليس Mapping")
        return None
    if kind == "schedule":
        if not str(params.get("every_minutes", "")).strip().lstrip("-").isdigit():
            problems.append("schedule يتطلب every_minutes رقميًا")
        elif int(params["every_minutes"]) < 1:
            problems.append("every_minutes لا يقل عن 1")
    elif kind == "file_watch":
        path = str(params.get("path", "")).strip()
        if not path or path.startswith("~") or ".." in path:
            problems.append(f"مسار مراقبة غير آمن: {path!r}")
    elif kind == "manual":
        if params:
            problems.append("manual لا يقبل باراميترات")
    return {"kind": kind, "params": dict(params)}


def _validate_steps(steps: Any, problems: list) -> list:
    if not isinstance(steps, list) or not steps:
        problems.append("steps قائمة غير فارغة مطلوبة")
        return []
    normalized: list = []
    seen_ids: set = set()
    for index, step in enumerate(steps):
        if not isinstance(step, Mapping):
            problems.append(f"خطوة [{index}] ليست Mapping")
            continue
        step_id = str(step.get("step_id", "")).strip()
        action = str(step.get("action", "")).strip()
        if not step_id:
            problems.append(f"خطوة [{index}]: step_id مطلوب")
            continue
        if step_id in seen_ids:
            problems.append(f"خطوة [{index}]: معرف مكرر {step_id!r}")
            continue
        seen_ids.add(step_id)
        if action not in ACTION_KINDS:
            problems.append(f"خطوة [{index}]: إجراء غير معروف {action!r}")
            continue
        params = step.get("params", {})
        if not isinstance(params, Mapping):
            problems.append(f"خطوة [{index}]: params ليست Mapping")
            continue
        on_error = str(step.get("on_error", "stop"))
        if on_error not in ON_ERROR:
            problems.append(f"خطوة [{index}]: on_error غير معروف {on_error!r}")
            continue
        normalized.append({"step_id": step_id, "action": action,
                           "params": dict(params), "on_error": on_error})
    return normalized


def _validate_guards(guards: Any, problems: list) -> dict:
    if guards is None:
        return {"max_steps": 50, "dry_run_only": False, "require_confirmation": False}
    if not isinstance(guards, Mapping):
        problems.append("guards ليس Mapping")
        return {}
    normalized: dict = {}
    max_steps = guards.get("max_steps", 50)
    if not isinstance(max_steps, int) or isinstance(max_steps, bool) or max_steps < 1:
        problems.append(f"max_steps غير صالح: {max_steps!r}")
    else:
        normalized["max_steps"] = max_steps
    for key in ("dry_run_only", "require_confirmation"):
        value = guards.get(key, False)
        if not isinstance(value, bool):
            problems.append(f"{key} يجب أن يكون bool: {value!r}")
        else:
            normalized[key] = value
    return normalized


def validate_plan(raw: Mapping) -> list:
    """كل مشاكل خطة — قائمة فارغة تعني خطة قابلة للتطبيق منطقيًا."""
    problems: list = []
    if not isinstance(raw, Mapping):
        return ["الخطة ليست Mapping"]
    if not str(raw.get("plan_id", "")).strip():
        problems.append("plan_id مطلوب")
    _validate_trigger(raw.get("trigger"), problems)
    steps = _validate_steps(raw.get("steps"), problems)
    guards = _validate_guards(raw.get("guards"), problems)
    max_steps = guards.get("max_steps", 50)
    if isinstance(max_steps, int) and len(steps) > max_steps:
        problems.append(f"عدد الخطوات {len(steps)} يتجاوز الحاجز {max_steps}")
    return problems


def normalize_plan(raw: Mapping) -> dict:
    """يطبع خطة سليمة إلى الشكل الموحد — يرفع PlanError عند مشاكل."""
    problems = validate_plan(raw)
    if problems:
        raise PlanError("خطة غير صالحة: " + "؛ ".join(problems))
    guards = _validate_guards(raw.get("guards"), [])
    return {
        "plan_id": str(raw["plan_id"]).strip(),
        "trigger": _validate_trigger(raw.get("trigger"), []),
        "steps": _validate_steps(raw.get("steps"), []),
        "guards": guards,
    }


def to_json(plan: Mapping) -> str:
    """تسلسل خطة مطبعة إلى JSON عربي مقروء — round-trip موثوق."""
    normalized = normalize_plan(plan)
    return json.dumps(normalized, ensure_ascii=False, indent=2, sort_keys=True)


def from_json(text: str) -> dict:
    """فك JSON إلى خطة مطبعة — يرفع PlanError عند أي خلل مذكور."""
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as exc:
        raise PlanError(f"JSON مكسور: {exc}") from exc
    return normalize_plan(raw)


def plan_summary(plan: Mapping) -> dict:
    """ملخص عرض: مشغل + عدد خطوات + أفعال مميزة — للوحة الأتمتة."""
    normalized = normalize_plan(plan)
    actions = sorted({step["action"] for step in normalized["steps"]})
    return {
        "plan_id": normalized["plan_id"],
        "trigger": normalized["trigger"]["kind"],
        "steps": len(normalized["steps"]),
        "actions": actions,
        "dry_run_only": normalized["guards"].get("dry_run_only", False),
    }
