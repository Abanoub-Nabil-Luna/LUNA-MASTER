# -*- coding: utf-8 -*-
"""قواعد جودة الإجابات (النظام 30) — DSL صغير: تعريف، تحقق، تطبيق.

مختبر الجودة يحتاج لغة قواعد يكتب بها المالك متطلباته على إجابات LOKY
دون كود: قواعد تصريحية بفحوصات ثابتة وأشدّة معروفة، تُحقن في نظام
القياس قبل أي عرض للوحة الجودة.

العقد:
- القاعدة dict بمفاتيح: rule_id, check, params, severity, enabled.
- الفحوصات الثابتة: min_length, max_length, contains_any, contains_none,
  regex_present, regex_absent, max_sentences, code_fenced, no_placeholder,
  starts_with_any.
- الأشدّة: error (تبطّل)، warning (تُنقص)، info (تُسجل فقط).
- التقييم خالص: نص → ملاحظات. لا I/O ولا شبكة ولا حزم خارجية.
- المدخل التالف لا يُفشل الدفعة: يُحصى في skipped ويعود السبب.
"""
from __future__ import annotations

import re
from typing import Any, Iterable, Mapping, Sequence

__all__ = [
    "CHECKS",
    "SEVERITIES",
    "SEVERITY_WEIGHTS",
    "RuleError",
    "normalize_rule",
    "validate_ruleset",
    "evaluate_rule",
    "evaluate_ruleset",
    "ruleset_score",
]

CHECKS = (
    "min_length",
    "max_length",
    "contains_any",
    "contains_none",
    "regex_present",
    "regex_absent",
    "max_sentences",
    "code_fenced",
    "no_placeholder",
    "starts_with_any",
)

SEVERITIES = ("error", "warning", "info")
SEVERITY_WEIGHTS = {"error": 25, "warning": 10, "info": 0}

_PLACEHOLDER_RE = re.compile(r"(TODO|TBD|FIXME|\bxxx\b|\[\[.*?\]\])", re.IGNORECASE)
_FENCE = "\u0060" * 3
_FENCE_RE = re.compile("(?s)" + _FENCE + r"[\w-]*\n.*?" + _FENCE)


class RuleError(ValueError):
    """قاعدة غير صالحة — تُرفض عند التعريف لا عند التقييم."""


def normalize_rule(raw: Mapping[str, Any]) -> dict:
    """يطبع قاعدة خام إلى القاموس الموحد ويتحقق من ثباتاته — يرفع RuleError."""
    if not isinstance(raw, Mapping):
        raise RuleError("القاعدة ليست Mapping")
    rule_id = str(raw.get("rule_id", "")).strip()
    check = str(raw.get("check", "")).strip()
    if not rule_id:
        raise RuleError("rule_id مطلوب")
    if check not in CHECKS:
        raise RuleError(f"فحص غير معروف: {check!r}")
    severity = str(raw.get("severity", "error")).strip().lower()
    if severity not in SEVERITIES:
        raise RuleError(f"شدة غير معروفة: {severity!r}")
    params = raw.get("params")
    if not isinstance(params, Mapping):
        raise RuleError("params يجب أن يكون Mapping")
    enabled = raw.get("enabled", True)
    if not isinstance(enabled, bool):
        raise RuleError("enabled يجب أن يكون bool")
    _validate_check_params(check, params)
    return {
        "rule_id": rule_id,
        "check": check,
        "params": dict(params),
        "severity": severity,
        "enabled": enabled,
    }


def _validate_check_params(check: str, params: Mapping[str, Any]) -> None:
    """ثباتات كل فحص — فشل مبكر بأسباب نصية واضحة."""
    if check == "min_length":
        _positive_int(params, "min", 1)
    elif check == "max_length":
        _positive_int(params, "max", 1)
    elif check == "max_sentences":
        _positive_int(params, "max", 1)
    elif check in ("contains_any", "contains_none", "starts_with_any"):
        phrases = params.get("phrases")
        if not isinstance(phrases, Sequence) or isinstance(phrases, str) or not phrases:
            raise RuleError(f"{check} يتطلب قائمة phrases غير فارغة")
        if any(not isinstance(p, str) or not p for p in phrases):
            raise RuleError(f"{check}: كل عبارة نص غير فارغ")
    elif check in ("regex_present", "regex_absent"):
        pattern = params.get("pattern")
        if not isinstance(pattern, str) or not pattern:
            raise RuleError(f"{check} يتطلب pattern نصيًا")
        try:
            re.compile(pattern)
        except re.error as exc:
            raise RuleError(f"نمط غير صالح في {check}: {exc}") from exc


def _positive_int(params: Mapping[str, Any], key: str, minimum: int) -> None:
    value = params.get(key)
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise RuleError(f"{key} يجب أن يكون int ≥ {minimum}: {value!r}")


def _sentence_count(text: str) -> int:
    """عد الجمل على فواصل . ! ? العربية والأجنبية — تقدير عملي موثق."""
    stripped = text.strip()
    if not stripped:
        return 0
    parts = re.split(r"[.!?؟]+", stripped)
    return len([p for p in parts if p.strip()])


def evaluate_rule(rule: Mapping[str, Any], text: str) -> dict | None:
    """يطبق قاعدة واحدة على نص — يعيد ملاحظة أو None عند الالتزام.

    القاعدة المعطلة (enabled=False) تُتجاهل صراحةً بلا ملاحظة ولا عدّاد.
    """
    rule = normalize_rule(rule)
    if not rule["enabled"]:
        return None
    params = rule["params"]
    check = rule["check"]
    violated = False
    detail = ""
    if check == "min_length":
        violated = len(text) < params["min"]
        detail = f"الطول {len(text)} أقل من {params['min']}"
    elif check == "max_length":
        violated = len(text) > params["max"]
        detail = f"الطول {len(text)} أكبر من {params['max']}"
    elif check == "contains_any":
        violated = not any(p.lower() in text.lower() for p in params["phrases"])
        detail = "لا عبارة من المطلوب موجودة"
    elif check == "contains_none":
        hit = next((p for p in params["phrases"] if p.lower() in text.lower()), None)
        violated = hit is not None
        detail = f"عبارة ممنوعة موجودة: {hit!r}" if hit else ""
    elif check == "regex_present":
        violated = re.search(params["pattern"], text) is None
        detail = "النمط المطلوب غير موجود"
    elif check == "regex_absent":
        found = re.search(params["pattern"], text)
        violated = found is not None
        detail = f"النمط الممنوع موجود" if found else ""
    elif check == "max_sentences":
        count = _sentence_count(text)
        violated = count > params["max"]
        detail = f"عدد الجمل {count} أكبر من {params['max']}"
    elif check == "code_fenced":
        violated = _FENCE_RE.search(text) is None
        detail = "لا كتلة كود محوّرة"
    elif check == "no_placeholder":
        found = _PLACEHOLDER_RE.search(text)
        violated = found is not None
        detail = f"علامة ناقص: {found.group(0)!r}" if found else ""
    elif check == "starts_with_any":
        violated = not any(text.strip().startswith(p) for p in params["phrases"])
        detail = "البداية خارج العبارات المسموحة"
    if not violated:
        return None
    return {"rule_id": rule["rule_id"], "check": check,
            "severity": rule["severity"], "detail": detail}


def validate_ruleset(rules: Iterable[Mapping[str, Any]]) -> list[str]:
    """يتحقق من طقم القواعد ويعيد جميع المشكلات دون إسقاط القواعد الصالحة."""
    if isinstance(rules, (str, bytes, Mapping)) or not isinstance(rules, Iterable):
        raise RuleError("طقم القواعد يجب أن يكون تسلسلاً من القواعد")
    problems: list[str] = []
    seen: set[str] = set()
    for raw in rules:
        try:
            normalized = normalize_rule(raw)
        except RuleError as exc:
            problems.append(str(exc))
            continue
        rule_id = normalized["rule_id"]
        if rule_id in seen:
            problems.append(f"معرّف قاعدة مكرر: {rule_id}")
        else:
            seen.add(rule_id)
    return problems


def evaluate_ruleset(
    rules: Iterable[Mapping[str, Any]],
    answers: Iterable[Mapping[str, Any]],
) -> dict:
    """يطبق طقم القواعد على دفعة إجابات {answer_id, text} — تقرير شفاف.

    كل إجابة تُقيَّم على كل القواعد النشطة؛ قاعدة تالفة تُحصى skipped
    مع سببها ولا تُفشل الدفعة — لوحة الجودة صادقة لا هشة.
    """
    normalized: list[dict] = []
    skipped: list[str] = []
    for raw in rules:
        try:
            normalized.append(normalize_rule(raw))
        except RuleError as exc:
            skipped.append(str(exc))
    findings: dict[str, list[dict]] = {}
    processed = 0
    invalid_answers = 0
    for answer in answers:
        if not isinstance(answer, Mapping) or not str(answer.get("answer_id", "")).strip():
            invalid_answers += 1
            continue
        answer_id = str(answer["answer_id"])
        text = answer.get("text")
        if not isinstance(text, str):
            invalid_answers += 1
            continue
        processed += 1
        notes = []
        for rule in normalized:
            note = evaluate_rule(rule, text)
            if note is not None:
                notes.append(note)
        findings[answer_id] = notes
    return {"rules_active": len(normalized), "rules_skipped": skipped,
            "answers_processed": processed, "answers_invalid": invalid_answers,
            "findings": findings}


def ruleset_score(report: Mapping[str, Any]) -> dict:
    """يحوّل تقرير التقييم إلى درجة 0..100 لكل إجابة — أوزان الأشدّة مثبتة.

    الدرجة تبدأ 100 وتُنقص بوزن الشدة، مظلمة عند الصفر؛ الإجابات بلا
    ملاحظات تُدرج 100 صراحة حتى لا يبدو الغياب فجوة قياس.
    """
    findings = report.get("findings", {})
    scores: dict[str, int] = {}
    for answer_id, notes in findings.items():
        penalty = sum(SEVERITY_WEIGHTS.get(note["severity"], 0) for note in notes)
        scores[answer_id] = max(0, 100 - penalty)
    return {"scores": scores, "scale": "0..100",
            "weights": dict(SEVERITY_WEIGHTS)}
