"""Outbound secret-scanning gate for export bundles (system #49 support).

A thin, fail-closed policy layer on top of
modules.foundation.outbound_guard.find_outbound_secrets: it decides whether an
export bundle may leave the environment, records one verdict per file, and
renders a deterministic Arabic report. It adds no detection logic of its own —
فقط طبقة قرار وحدود صريحة، وأي شك يُترجم إلى منع.

Design:
- GateConfig: سياسة مجمّدة (تجاهل أنواع إيجابيات محددة صراحةً، وفتحة موثقة
  للحمولات غير القابلة للفحص)؛
- evaluate(payload): يسمح فقط بلا أي إيجابية فعّالة؛ الحمولة غير القابلة
  للفحص أو العميقة أو الدائرية تُمنع ولا تُرمى كاستثناء؛
- scan_bundle(files): قرار لكل ملف بأسماء مرتبة حتميًا، والكتلة الأكبر من
  السقف تُمنع كلها بدل فحص جزئي صامت؛
- render_bundle(report): تقرير عربي حتمي قابل للتدقيق.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from modules.foundation.outbound_guard import find_outbound_secrets

# حدود صارمة: لا عمق لانهائي ولا كتلة بلا سقف.
_MAX_DEPTH = 24
_MAX_FILES = 200

_VERDICT_ALLOW = "allow"
_VERDICT_BLOCK = "block"


class GateError(ValueError):
    """خطأ استخدام لباب بوابة الأسرار (مدخلات خاطئة البنية)."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _check_scannable(value: Any, depth: int = 0, seen: set[int] | None = None) -> str | None:
    """يتأكد أن الحمولة قابلة للمسح الآمن قبل تمريرها لكاشف الأساس.

    يعيد None إن كانت قابلة، وإلا رمز سبب: عمق زائد، دورة، أو نوع غير مدعوم.
    """
    if seen is None:
        seen = set()
    if depth > _MAX_DEPTH:
        return "payload_too_deep"
    if value is None or isinstance(value, (str, int, float, bool)):
        return None
    if isinstance(value, (list, tuple, set, frozenset)):
        marker = id(value)
        if marker in seen:
            return "payload_cyclic"
        seen.add(marker)
        for item in value:
            reason = _check_scannable(item, depth + 1, seen)
            if reason is not None:
                return reason
        seen.discard(marker)
        return None
    if isinstance(value, dict):
        marker = id(value)
        if marker in seen:
            return "payload_cyclic"
        seen.add(marker)
        for key, item in value.items():
            for candidate in (key, item):
                reason = _check_scannable(candidate, depth + 1, seen)
                if reason is not None:
                    return reason
        seen.discard(marker)
        return None
    return "payload_unscannable"


@dataclass(frozen=True)
class GateConfig:
    """سياسة البوابة: افتراضيها أشد ما يمكن، وأي استثناء موثق هنا."""

    ignore_kinds: frozenset[str] = field(default_factory=frozenset)
    allow_unscannable: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.ignore_kinds, frozenset):
            raise GateError("ignore_kinds_invalid", "يجب أن تكون ignore_kinds مجموعة مجمّدة من النصوص")
        for kind in self.ignore_kinds:
            if not isinstance(kind, str) or not kind:
                raise GateError("ignore_kinds_invalid", "يجب أن تكون ignore_kinds مجموعة مجمّدة من النصوص")


@dataclass(frozen=True)
class GateDecision:
    """قرار ملف واحد: verdict + الإيجابيات الخام والفعالة وأسباب رمزية."""

    verdict: str
    findings: tuple[str, ...]
    effective_findings: tuple[str, ...]
    reasons: tuple[str, ...]

    @property
    def allowed(self) -> bool:
        return self.verdict == _VERDICT_ALLOW


def evaluate(payload: Any, config: GateConfig | None = None) -> GateDecision:
    """يفحص حمولة واحدة ويعيد قرارًا؛ لا يرمي استثناءات للحمولات الشاذة."""
    config = config or GateConfig()
    if not isinstance(config, GateConfig):
        raise GateError("config_invalid", "الإعدادات يجب أن تكون GateConfig")
    unscannable_reason = _check_scannable(payload)
    if unscannable_reason is not None:
        if config.allow_unscannable:
            return GateDecision(
                verdict=_VERDICT_ALLOW,
                findings=(),
                effective_findings=(),
                reasons=(unscannable_reason + "_ignored",),
            )
        return GateDecision(
            verdict=_VERDICT_BLOCK,
            findings=(),
            effective_findings=(),
            reasons=(unscannable_reason,),
        )
    findings = find_outbound_secrets(payload)
    effective = tuple(f for f in findings if f not in config.ignore_kinds)
    verdict = _VERDICT_ALLOW if not effective else _VERDICT_BLOCK
    return GateDecision(
        verdict=verdict,
        findings=tuple(findings),
        effective_findings=effective,
        reasons=(),
    )


@dataclass(frozen=True)
class BundleReport:
    """تقرير كتلة صادرة: قرار لكل ملف + قرار كلي منع لأي منع."""

    verdict: str
    decisions: tuple[tuple[str, GateDecision], ...]
    total_files: int
    flagged_files: tuple[str, ...]

    @property
    def allowed(self) -> bool:
        return self.verdict == _VERDICT_ALLOW


def scan_bundle(files: Mapping[str, Any], config: GateConfig | None = None) -> BundleReport:
    """يفحص كتلة ملفات صادرة بأسماء مرتبة حتميًا ويفشل مغلقًا عند الشك."""
    config = config or GateConfig()
    if not isinstance(files, Mapping):
        raise GateError("bundle_not_mapping", "الكتلة يجب أن تكون قاموسًا من اسم الملف إلى حمولته")
    if len(files) > _MAX_FILES:
        # فشل مغلق: كتلة أكبر من السقف تُمنع كلها، ولا فحص جزئي صامت.
        return BundleReport(
            verdict=_VERDICT_BLOCK,
            decisions=(),
            total_files=len(files),
            flagged_files=(),
        )
    decisions: list[tuple[str, GateDecision]] = []
    flagged: list[str] = []
    for name in sorted(files):
        if not isinstance(name, str) or not name:
            raise GateError("file_name_invalid", "أسماء الملفات يجب أن تكون نصوصًا غير فارغة")
        decision = evaluate(files[name], config)
        decisions.append((name, decision))
        if not decision.allowed:
            flagged.append(name)
    verdict = _VERDICT_BLOCK if flagged else _VERDICT_ALLOW
    return BundleReport(
        verdict=verdict,
        decisions=tuple(decisions),
        total_files=len(files),
        flagged_files=tuple(flagged),
    )


def render_bundle(report: BundleReport) -> str:
    """يرندر التقرير عربيًا بشكل حتمي (نفس المدخل = نفس النص)."""
    if not isinstance(report, BundleReport):
        raise GateError("report_invalid", "المُرندَر يجب أن يكون BundleReport")
    if report.allowed:
        lines = ["بوابة أسرار الصادر — القرار: مسموح | ملفات: " + str(report.total_files) + " | عليها إيجابيات: 0"]
        for name, _decision in report.decisions:
            lines.append("- " + name + ": مسموح")
        return "\n".join(lines)
    head = (
        "بوابة أسرار الصادر — القرار: ممنوع | ملفات: " + str(report.total_files)
        + " | عليها إيجابيات: " + str(len(report.flagged_files))
    )
    lines = [head]
    for name, decision in report.decisions:
        if decision.allowed:
            lines.append("- " + name + ": مسموح")
            continue
        kinds = ", ".join(decision.effective_findings) if decision.effective_findings else "حمولة-غير-قابلة-للفحص"
        lines.append("- " + name + ": ممنوع (" + kinds + ")")
    return "\n".join(lines)


__all__ = [
    "GateConfig",
    "GateDecision",
    "GateError",
    "BundleReport",
    "evaluate",
    "scan_bundle",
    "render_bundle",
]
