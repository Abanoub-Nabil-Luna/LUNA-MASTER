"""Command-risk bridge: classifier -> dashboard registration plan (#52 glue).

System #52 audit gap: "ربط أوامر المجموعة الرابعة بسجل الأدوات الموحد وبوابة
الموافقات". The existing VEIO classifier (modules.core.safety.veio_command_risk)
assigns a risk level to shell text; the command dashboard (loky_command_dashboard)
owns lifecycle + approval gating. This bridge is the missing glue between them:

- plan_registration(): classify once, map the classifier's level vocabulary
  (safe/caution/destructive/critical) to a dashboard RiskLevel + approval
  requirement. CRITICAL is always blocked (fail-closed, not configurable).
- register_command(): register into a DashboardModel per the plan — blocked
  commands never reach the registry.
- describe_plan(): deterministic Arabic rendering for logs/previews.

Pure layer: classification and registration only — nothing here executes a
command, and approval decisions stay with the dashboard's live gate.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from modules.core.loky_command_dashboard import DashboardModel, RiskLevel
from modules.core.safety.veio_command_risk import classify_command

__all__ = [
    "CLASSIFIER_LEVELS",
    "BridgeError",
    "RegistrationPlan",
    "RiskMapping",
    "describe_plan",
    "plan_registration",
    "register_command",
]

# مفردات المصنّف الفعلية — أي مستوى آخر مجهول = حجز فشل-مغلق.
CLASSIFIER_LEVELS = frozenset({"safe", "caution", "destructive", "critical"})

_LEVEL_AR = {
    "safe": "آمن",
    "caution": "حذر",
    "destructive": "مدمّر",
    "critical": "حرج-محجوب",
}

_NAME_MAX = 80
_COMMAND_MAX = 100_000


class BridgeError(ValueError):
    """خطأ في جسر المخاطر مع رمز سبب قابل للفحص."""

    def __init__(self, reason: str, detail: str = "") -> None:
        super().__init__(f"{reason}" + (f": {detail}" if detail else ""))
        self.reason = reason


@dataclass(frozen=True)
class RiskMapping:
    """سياسة الربط: مستوى المصنّف -> خطورة اللوحة + شرط الموافقة.

    critical محجوب دائمًا ولا يمكن تهيئته لغير الحجز (فشل مغلق مقصود).
    """

    caution_approval_required: bool = True

    def map(self, level: str) -> "tuple[RiskLevel, bool]":
        """خريطة المستوى: تعيد (خطورة، موافقة مطلوبة) أو ترفض critical."""
        if level == "safe":
            return RiskLevel.LOW, False
        if level == "caution":
            return RiskLevel.MEDIUM, self.caution_approval_required
        if level == "destructive":
            return RiskLevel.HIGH, True
        # critical ومجهول: لا يُربط أبدًا — الحجز في plan_registration.
        raise BridgeError("level_not_mappable", level)


def _check_display_name(value: Any) -> str:
    if not isinstance(value, str):
        raise BridgeError("name_not_string")
    name = value.strip()
    if not name or len(name) > _NAME_MAX:
        raise BridgeError("name_invalid", str(value)[:40])
    return name


@dataclass(frozen=True)
class RegistrationPlan:
    """خطة تسجيل مجمّدة ناتجة عن تصنيف واحد — لا تنفيذ ولا I/O هنا."""

    display_name: str
    level: str
    risk: "RiskLevel | None"
    approval_required: bool
    blocked: bool
    summary_ar: str
    findings_count: int
    reasons: "tuple[str, ...]"


def plan_registration(
    command_text: Any,
    display_name: Any,
    *,
    mapping: RiskMapping | None = None,
) -> RegistrationPlan:
    """تصنيف مرة واحدة ثم خريطة إلى خطة تسجيل — كل فشل ينتهي محجوبًا."""
    name = _check_display_name(display_name)
    if mapping is None:
        mapping = RiskMapping()
    if not isinstance(mapping, RiskMapping):
        raise BridgeError("mapping_not_object")
    if not isinstance(command_text, str):
        raise BridgeError("command_not_string")
    if not command_text.strip():
        raise BridgeError("command_empty")
    if len(command_text) > _COMMAND_MAX:
        # فوق حد الجسر نفسه: حجز مباشر بلا تمرير للمصنّف.
        return RegistrationPlan(
            display_name=name, level="critical", risk=None, approval_required=True,
            blocked=True, summary_ar="الأمر أطول من حد الجسر الآمن.", findings_count=0,
            reasons=("bridge_limit_exceeded",),
        )

    # فشل المصنّف نفسه (أي استثناء) = حجز احترازي لا انهيار.
    try:
        result = classify_command(command_text)
    except Exception:  # noqa: BLE001 — فشل-مغلق مقصود لأي خلل في التصنيف
        return RegistrationPlan(
            display_name=name, level="critical", risk=None, approval_required=True,
            blocked=True, summary_ar="تعذّر التصنيف؛ الحجز احترازي.", findings_count=0,
            reasons=("classify_failed",),
        )

    if not isinstance(result, dict) or "level" not in result:
        return RegistrationPlan(
            display_name=name, level="critical", risk=None, approval_required=True,
            blocked=True, summary_ar="ناتج تصنيف غير متوقع؛ الحجز احترازي.", findings_count=0,
            reasons=("classify_shape_invalid",),
        )

    level = result["level"]
    summary_ar = result.get("summary") if isinstance(result.get("summary"), str) else ""
    findings = result.get("findings")
    findings_count = len(findings) if isinstance(findings, (list, tuple)) else 0

    if level not in CLASSIFIER_LEVELS:
        # مستوى مجهول من المصنّف = حجز فشل-مغلق.
        return RegistrationPlan(
            display_name=name, level=str(level)[:20], risk=None, approval_required=True,
            blocked=True, summary_ar=summary_ar, findings_count=findings_count,
            reasons=("unknown_level",),
        )
    if result.get("blocked") is True or level == "critical":
        return RegistrationPlan(
            display_name=name, level=level, risk=None, approval_required=True,
            blocked=True, summary_ar=summary_ar, findings_count=findings_count,
            reasons=("level_critical_blocked",),
        )

    risk, approval_required = mapping.map(level)
    return RegistrationPlan(
        display_name=name, level=level, risk=risk, approval_required=approval_required,
        blocked=False, summary_ar=summary_ar, findings_count=findings_count,
        reasons=("ok",),
    )


def register_command(
    model: Any,
    command_text: str,
    display_name: str,
    *,
    mapping: RiskMapping | None = None,
    at_ms: "int | None" = None,
) -> "tuple[Any, RegistrationPlan]":
    """تسجيل الأمر في اللوحة وفق الخطة — المحجوب لا يصل للسجل إطلاقًا."""
    if not isinstance(model, DashboardModel):
        raise BridgeError("model_invalid")
    plan = plan_registration(command_text, display_name, mapping=mapping)
    if plan.blocked:
        raise BridgeError("command_blocked", plan.summary_ar[:80])
    record = model.register(plan.display_name, plan.risk, approval_required=plan.approval_required, at_ms=at_ms)
    return record, plan


def describe_plan(plan: Any) -> str:
    """وصف عربي حتمي للخطة — للسجلات والمعاينات فقط، بلا أي I/O."""
    if not isinstance(plan, RegistrationPlan):
        raise BridgeError("plan_not_object")
    if plan.blocked:
        return "خطة التسجيل: {} — محجوب ({}) — {}".format(
            plan.display_name, _LEVEL_AR.get(plan.level, plan.level), plan.summary_ar
        )
    approval = "موافقة مطلوبة" if plan.approval_required else "بلا موافقة"
    return "خطة التسجيل: {} — مستوى {} — خطورة {} — {}".format(
        plan.display_name, _LEVEL_AR.get(plan.level, plan.level), plan.risk.value if plan.risk else "-", approval
    )

