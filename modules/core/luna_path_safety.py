"""Write-path safety validator: traversal, reserved names, extensions (pure).

Decides whether a relative path is safe to write for exports and reports:
لا هروب خارج الجذر، لا مسارات مطلقة، لا أسماء محجوزة، لا امتدادات خارج
القائمة المسموحة، ولا محارف تحكم. كل رفض برمز واضح ومسار معياري مقترح
عندما يكون الإصلاح ممكنًا (فواصل ويندوز، نقاط زائدة).

Design:
- SafetyPolicy مجمّدة: امتدادات مسموحة، أسماء محجوزة، سقف طول، سماح
  نقاط ضمن المكونات؛
- check_path(raw, policy): (مقبول؟، مسار معياري أو None، رمز رفض)؛
- normalize_suggestion: يصلح ما يُصلح فقط (فواصل، شرطة سفلية للمحارف
  الممنوعة) — لا صمت؛ الاقتراح يُعاد فحصه بنفس القواعد؛
- render_check: حكم عربي حتمي.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# حدود وقوائم صريحة.
_MAX_PATH = 240
_MAX_SEGMENT = 80
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
_UNSAFE_CHARS_RE = re.compile(r"[<>:\"|?*\u0000-\u001f]")

_RESERVED_NAMES = frozenset({"con", "prn", "aux", "nul"})
_RESERVED_WITH_EXT = frozenset({"com1", "com2", "lpt1", "lpt2"})
_DEFAULT_EXTENSIONS = frozenset({".md", ".json", ".txt", ".py", ".csv", ".log"})


class PathSafetyError(ValueError):
    """خطأ استخدام مدقق المسارات: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class SafetyPolicy:
    """سياسة أمان كتابة: قوائم مغلقة وحدود صريحة."""

    allowed_extensions: frozenset[str] = field(default_factory=lambda: _DEFAULT_EXTENSIONS)
    reserved_names: frozenset[str] = field(default_factory=lambda: _RESERVED_NAMES | _RESERVED_WITH_EXT)
    allow_dots_in_segments: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.allowed_extensions, frozenset) or not self.allowed_extensions:
            raise PathSafetyError("extensions_invalid", "الامتدادات المسموحة مجموعة مجمّدة غير فارغة")
        for extension in self.allowed_extensions:
            if not isinstance(extension, str) or not extension.startswith(".") or len(extension) < 2:
                raise PathSafetyError("extensions_invalid", "كل امتداد يبدأ بنقطة ويتبعه حرف واحد على الأقل")
        if not isinstance(self.reserved_names, frozenset):
            raise PathSafetyError("reserved_invalid", "الأسماء المحجوزة مجموعة مجمّدة")


@dataclass(frozen=True)
class PathCheck:
    """نتيجة فحص: مقبول؟، المسار المعياري أو الاقتراح، ورمز الرفض."""

    ok: bool
    normalized: str | None
    rejection_code: str | None
    suggestion: str | None = None


def _split_segments(raw: str) -> list[str]:
    return [segment for segment in raw.replace("\\", "/").split("/") if segment not in ("", "." )]


def normalize_suggestion(raw: str) -> str:
    """يقترح مسارًا نظيفًا: فواصل أمامية، حذف محارف غير آمنة، وشرطات سفلية."""
    if not isinstance(raw, str):
        raise PathSafetyError("raw_invalid", "المسار الخام يجب أن يكون نصًا")
    replaced = raw.replace("\\", "/")
    cleaned = _UNSAFE_CHARS_RE.sub("_", replaced)
    segments = [segment.strip().strip(".") or "_" for segment in cleaned.split("/") if segment.strip("./")]
    return "/".join(segments) if segments else "_"


def check_path(raw: str, policy: SafetyPolicy | None = None) -> PathCheck:
    """يفحص مسارًا نسبيًا لغرض الكتابة ويقرر حتميًا."""
    policy = policy or SafetyPolicy()
    if not isinstance(policy, SafetyPolicy):
        raise PathSafetyError("policy_invalid", "السياسة يجب أن تكون SafetyPolicy")
    if not isinstance(raw, str) or not raw.strip():
        return PathCheck(ok=False, normalized=None, rejection_code="path_empty")
    if _CONTROL_RE.search(raw):
        return PathCheck(ok=False, normalized=None, rejection_code="control_chars")
    if len(raw) > _MAX_PATH:
        return PathCheck(ok=False, normalized=None, rejection_code="path_too_long")
    if re.match(r"^[A-Za-z]:", raw) or raw.startswith("/"):
        return PathCheck(ok=False, normalized=None, rejection_code="absolute_path")
    segments = _split_segments(raw)
    if not segments:
        return PathCheck(ok=False, normalized=None, rejection_code="path_empty")
    if any(segment == ".." for segment in segments):
        return PathCheck(ok=False, normalized=None, rejection_code="traversal")
    for segment in segments:
        if len(segment) > _MAX_SEGMENT:
            return PathCheck(ok=False, normalized=None, rejection_code="segment_too_long")
        stem = segment.split(".")[0].lower()
        if stem in policy.reserved_names and (stem in _RESERVED_NAMES or segment.lower() == stem):
            return PathCheck(ok=False, normalized=None, rejection_code="reserved_name")
        if not policy.allow_dots_in_segments and segment.count(".") > 1 and not segment.startswith("."):
            pass  # الامتداد الوحيد يفحص أدناه؛ النقاط الإضافية تُرفض في القاعدة العامة:
        if not policy.allow_dots_in_segments and segment.count(".") > 1:
            return PathCheck(ok=False, normalized=None, rejection_code="multiple_dots")
    normalized = "/".join(segments)
    extension = "." + segments[-1].rsplit(".", 1)[-1].lower() if "." in segments[-1] else ""
    if extension not in policy.allowed_extensions:
        return PathCheck(ok=False, normalized=normalized, rejection_code="extension_not_allowed")
    return PathCheck(ok=True, normalized=normalized, rejection_code=None)


def check_or_suggest(raw: str, policy: SafetyPolicy | None = None) -> PathCheck:
    """يفحص، وإن رُفض يفحص اقتراحًا معياريًا؛ الاقتراح لا يمرّ إلا بنفس القواعد."""
    first = check_path(raw, policy)
    if first.ok:
        return first
    suggested = normalize_suggestion(raw) if isinstance(raw, str) else None
    if suggested:
        retry = check_path(suggested, policy)
        if retry.ok:
            return PathCheck(ok=False, normalized=None, rejection_code=first.rejection_code, suggestion=retry.normalized)
    return first


def render_check(path: str, check: PathCheck) -> str:
    """يرندر نتيجة الفحص عربيًا بشكل حتمي."""
    if not isinstance(check, PathCheck):
        raise PathSafetyError("check_invalid", "المُرندَر يتطلب PathCheck")
    if check.ok:
        return "فحص المسار — مقبول: " + (check.normalized or "")
    line = "فحص المسار — مرفوض: " + path + " (" + str(check.rejection_code) + ")"
    if check.suggestion:
        line += " | اقتراح: " + check.suggestion
    return line


__all__ = [
    "PathSafetyError",
    "SafetyPolicy",
    "PathCheck",
    "normalize_suggestion",
    "check_path",
    "check_or_suggest",
    "render_check",
]
