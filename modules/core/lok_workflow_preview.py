"""Workflow definition validation and safe dry-run preview (system #18).

Covers the code half of the audit gap for system 18 (workflow_builder):
"منشئ سير عمل مرئي فوق محرك الأتمتة مع معاينة الخطوات قبل التنفيذ".
هذا الموديول هو نواة التحقق والمعاينة النصية فقط؛ الرسم في الواجهة والتنفيذ
الفعلي يبقيان في طبقتيهما (modules/ui/workflow_builder.py ومحرك الأتمتة).

Design:
- declarative step catalog with typed params and risk classes;
- fail-closed validation: unknown types or params, missing params, duplicate
  or dangling step ids, cycles, unreachable steps, and hard size bounds;
- deterministic textual preview in topological order, with secret-looking
  param values redacted via modules.foundation.outbound_guard so previews
  never leak credentials;
- no I/O and no execution: preview only (المعاينة لا تنفّذ شيئًا أبدًا).
"""

import math
import re
from dataclasses import dataclass
from typing import Any, Mapping

from modules.foundation.outbound_guard import find_outbound_secrets

_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]{1,63}$")

# كتالوج الخطوات: نوع كل وسيط وفئة خطورة الخطوة — أقل صلاحية لازمة.
STEP_CATALOG: dict[str, dict[str, str]] = {
    "delay": {"seconds": "number", "risk": "read"},
    "http_fetch": {"url": "string", "method": "string", "risk": "network"},
    "file_read": {"path": "string", "risk": "read"},
    "file_write": {"path": "string", "content": "string", "risk": "write"},
    "notify": {"title": "string", "body": "string", "risk": "write"},
    "run_command": {"command": "string", "risk": "critical"},
}

_RISK_ORDER = {"read": 0, "write": 1, "network": 2, "critical": 3}


@dataclass(frozen=True)
class WorkflowConfig:
    max_steps: int = 64
    max_risk: str = "critical"
    max_params_per_step: int = 16
    max_next_per_step: int = 8
    max_string_param_chars: int = 8_000

    def allows_risk(self, risk: str) -> bool:
        return _RISK_ORDER.get(risk, 99) <= _RISK_ORDER.get(self.max_risk, 3)


@dataclass(frozen=True)
class WorkflowCheck:
    allowed: bool
    reasons: tuple[str, ...]
    order: tuple[str, ...] = ()
    overall_risk: str = "none"


def _deny(*reasons: str) -> WorkflowCheck:
    return WorkflowCheck(allowed=False, reasons=tuple(dict.fromkeys(reasons)))


def _param_type_ok(value: Any, expected: str, config: WorkflowConfig) -> bool:
    if expected == "string":
        return isinstance(value, str) and len(value) <= config.max_string_param_chars
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    if expected == "bool":
        return isinstance(value, bool)
    return False


def validate_workflow(workflow: Mapping[str, Any], config: WorkflowConfig | None = None) -> WorkflowCheck:
    """يتحقق من التعريف كله قبل أي معاينة — فشل مغلق بأسباب قابلة للفحص."""
    config = config or WorkflowConfig()
    if not isinstance(workflow, dict):
        return _deny("workflow_not_object")

    name = workflow.get("name")
    if not isinstance(name, str) or not _NAME_RE.fullmatch(name):
        return _deny("invalid_workflow_name")

    steps = workflow.get("steps")
    if not isinstance(steps, list) or not steps:
        return _deny("steps_not_list")
    if len(steps) > config.max_steps:
        return _deny("too_many_steps")

    reasons: list[str] = []
    seen_ids: set[str] = set()
    order: list[str] = []
    types: dict[str, str] = {}
    all_ids: set[str] = set()
    for step in steps:
        if isinstance(step, dict) and isinstance(step.get("id"), str):
            all_ids.add(step["id"])

    for step in steps:
        if not isinstance(step, dict):
            reasons.append("step_not_object")
            continue
        step_id = step.get("id")
        if not isinstance(step_id, str) or not _NAME_RE.fullmatch(step_id):
            reasons.append("invalid_step_id")
            continue
        if step_id in seen_ids:
            reasons.append("duplicate_step_id:" + step_id)
            continue
        seen_ids.add(step_id)
        order.append(step_id)

        step_type = step.get("type")
        spec = STEP_CATALOG.get(step_type) if isinstance(step_type, str) else None
        if spec is None:
            reasons.append("unknown_step_type:" + step_id)
            continue
        types[step_id] = step_type

        params = step.get("params") or {}
        if not isinstance(params, dict):
            reasons.append("params_not_object:" + step_id)
            continue
        if len(params) > config.max_params_per_step:
            reasons.append("too_many_params:" + step_id)
            continue
        expected = {key: kind for key, kind in spec.items() if key != "risk"}
        for key in params:
            if key not in expected:
                reasons.append("unknown_param:" + step_id + ":" + key)
        for key, expected_type in expected.items():
            if key not in params:
                reasons.append("missing_param:" + step_id + ":" + key)
            elif not _param_type_ok(params[key], expected_type, config):
                reasons.append("bad_param_type:" + step_id + ":" + key)

        nxt = step.get("next") or []
        if not isinstance(nxt, list):
            reasons.append("next_not_list:" + step_id)
            continue
        if len(nxt) > config.max_next_per_step:
            reasons.append("too_many_next:" + step_id)
        if len(set(nxt)) != len(nxt):
            reasons.append("duplicate_next:" + step_id)
        for target in nxt:
            if not isinstance(target, str):
                reasons.append("bad_next_ref:" + step_id)
            elif target == step_id:
                reasons.append("cycle_detected")
            elif target not in all_ids:
                reasons.append("dangling_next:" + step_id + ":" + target)

    if reasons:
        return _deny(*reasons)

    # فحص الدورات بخوارزمية Kahn ثم الوصولية من الجذور.
    indegree = {step_id: 0 for step_id in order}
    edges: dict[str, list[str]] = {step_id: [] for step_id in order}
    for step in steps:
        source = step["id"]
        for target in step.get("next") or []:
            indegree[target] += 1
            edges[source].append(target)

    queue = [step_id for step_id in order if indegree[step_id] == 0]
    topo: list[str] = []
    while queue:
        current = queue.pop(0)
        topo.append(current)
        for target in edges[current]:
            indegree[target] -= 1
            if indegree[target] == 0:
                queue.append(target)
    if len(topo) != len(order):
        return _deny("cycle_detected")

    reachable = set(topo)
    unreachable = [step_id for step_id in order if step_id not in reachable]
    if unreachable:
        return _deny(*("unreachable_step:" + step_id for step_id in unreachable))

    overall = "read"
    for step_id in order:
        risk = STEP_CATALOG[types[step_id]]["risk"]
        if _RISK_ORDER[risk] > _RISK_ORDER[overall]:
            overall = risk
    if not config.allows_risk(overall):
        return _deny("risk_above_policy:" + overall)

    return WorkflowCheck(allowed=True, reasons=("ok",), order=tuple(topo), overall_risk=overall)


def _render_params(params: Mapping[str, Any]) -> str:
    """يمثّل الوسائط نصيًا مع إخفاء أي قيمة تشبه الأسرار وقص الطويل منها."""
    parts: list[str] = []
    for key, value in params.items():
        if isinstance(value, str):
            if find_outbound_secrets(value):
                rendered = "<redacted>"
            elif len(value) > 60:
                rendered = value[:57] + "..."
            else:
                rendered = value
        else:
            rendered = repr(value)
        parts.append(key + "=" + rendered)
    if not parts:
        return ""
    return " " + " ".join(parts)


def preview_workflow(workflow: Mapping[str, Any], config: WorkflowConfig | None = None) -> dict[str, Any]:
    """معاينة جافة نصية بالترتيب الطوبولوجي — لا تنفيذ ولا وصول لملفات أو شبكة."""
    check = validate_workflow(workflow, config)
    if not check.allowed:
        return {"allowed": False, "reasons": check.reasons, "lines": []}

    steps_by_id = {step["id"]: step for step in workflow["steps"]}
    lines: list[str] = []
    for index, step_id in enumerate(check.order, start=1):
        step = steps_by_id[step_id]
        step_type = step["type"]
        risk = STEP_CATALOG[step_type]["risk"]
        lines.append(str(index) + ". [" + risk + "] " + step_type + " (" + step_id + ")" + _render_params(step.get("params") or {}))

    return {
        "allowed": True,
        "order": list(check.order),
        "overall_risk": check.overall_risk,
        "lines": lines,
        "warnings": ("preview_only_no_execution",),
    }


__all__ = [
    "STEP_CATALOG",
    "WorkflowConfig",
    "WorkflowCheck",
    "validate_workflow",
    "preview_workflow",
]

