"""Profile-to-memory legitimacy binding gate (evolution & personalization, #10).

System #10 audit gap: "ربط الملف الشخصي بالذاكرة المشروعة بالمستخدم فقط".
Existing memory stores (loky_daily_memory and friends) enforce policy per memory
KIND; none of them gates which USER's memory may be attached to which profile.
This module adds that missing gate as a pure, I/O-free layer that composes with
the existing stores:

- MemoryDescriptor: strictly validated memory metadata (owner, kind, source,
  sensitivity, expiry) with an explicit source vocabulary.
- ConsentRecord: auditable consent covering specific memory kinds per owner.
- LegitimacyPolicy + decide(): ordered, fail-closed checks — owner exact-match,
  allowed source, consent for sensitive kinds, memory expiry.
- ProfileBindingRegistry: bounded bindings; bind() refuses denied decisions,
  consent revocation deactivates dependent bindings without deleting audit rows.

Kind names mirror POLICY_MEMORY_KINDS in loky_daily_memory for alignment, but
the module stays import-free from memory internals by design.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from typing import Any, Iterable, Mapping

__all__ = [
    "BINDABLE_KINDS",
    "BINDING_DENIED_SOURCES",
    "BINDING_ALLOWED_SOURCES",
    "DEFAULT_SENSITIVE_KINDS",
    "BindingDenied",
    "BindingDecision",
    "BindingRecord",
    "ConsentRecord",
    "LegitimacyPolicy",
    "MemoryDescriptor",
    "ProfileBindingRegistry",
    "RegistryError",
    "describe_decision",
]

# أنواع الذاكرة القابلة للربط — محاذاة أسماء مع POLICY_MEMORY_KINDS في loky_daily_memory.
BINDABLE_KINDS = frozenset({"preferences", "task_context", "corrections", "conversation_summary"})

# مصادر مشروعة (مُعلنة من المستخدم) مقابل مصادر مرفوضة مبدئيًا للربط.
BINDING_ALLOWED_SOURCES = frozenset({"explicit_user", "user_document", "confirmed_preference"})
BINDING_DENIED_SOURCES = frozenset({"inferred", "third_party", "shared_session", "unknown"})

# الأنواع الحساسة افتراضيًا: ملخص محادثة قد يحمل سياقًا خاصًا حتى بلا نص خام.
DEFAULT_SENSITIVE_KINDS = frozenset({"conversation_summary"})

_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{2,63}$")
_MEMORY_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,79}$")
_MAX_AGE_LIMIT_MS = 100 * 365 * 24 * 3600 * 1000


class RegistryError(ValueError):
    """خطأ إدخال في سجل الربط مع رمز سبب قابل للفحص."""

    def __init__(self, reason: str, detail: str = "") -> None:
        super().__init__(f"{reason}" + (f": {detail}" if detail else ""))
        self.reason = reason


BindingDenied = RegistryError


def _check_id(value: Any, reason: str, pattern) -> str:
    if not isinstance(value, str) or not pattern.match(value):
        raise RegistryError(reason, str(value)[:40])
    return value


def _check_ms(value: Any, reason: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 2 ** 53:
        raise RegistryError(reason)
    return value


@dataclass(frozen=True)
class MemoryDescriptor:
    """وصف ذاكرة مجمد ومتحقق منه — بيانات وصفية فقط، لا نص الذاكرة نفسه."""

    memory_id: str
    owner_id: str
    kind: str
    source: str
    created_at_ms: int
    expires_at_ms: "int | None" = None

    def __post_init__(self) -> None:
        _check_id(self.memory_id, "memory_id_invalid", _MEMORY_ID_RE)
        _check_id(self.owner_id, "owner_id_invalid", _ID_RE)
        if self.kind not in BINDABLE_KINDS:
            raise RegistryError("kind_not_bindable", str(self.kind)[:40])
        if self.source not in (BINDING_ALLOWED_SOURCES | BINDING_DENIED_SOURCES):
            raise RegistryError("source_unknown", str(self.source)[:40])
        _check_ms(self.created_at_ms, "timestamp_invalid")
        if self.expires_at_ms is not None:
            _check_ms(self.expires_at_ms, "timestamp_invalid")
            if self.expires_at_ms < self.created_at_ms:
                raise RegistryError("expiry_before_creation")

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MemoryDescriptor":
        """بناء صارم من قاموس: مفاتيح زائدة أو ناقصة = رفض (فشل مغلق)."""
        required = {"memory_id", "owner_id", "kind", "source", "created_at_ms"}
        optional = {"expires_at_ms"}
        if not isinstance(data, Mapping):
            raise RegistryError("descriptor_not_object")
        keys = set(data.keys())
        if keys - (required | optional):
            raise RegistryError("descriptor_extra_keys", ",".join(sorted(keys - (required | optional)))[:80])
        if required - keys:
            raise RegistryError("descriptor_missing_keys", ",".join(sorted(required - keys))[:80])
        return cls(
            memory_id=data["memory_id"],
            owner_id=data["owner_id"],
            kind=data["kind"],
            source=data["source"],
            created_at_ms=data["created_at_ms"],
            expires_at_ms=data.get("expires_at_ms"),
        )


@dataclass(frozen=True)
class ConsentRecord:
    """موافقة موثقة: مالك محدد، أنواع محددة، مدى زمني وإمكانية سحب."""

    consent_id: str
    owner_id: str
    kinds: "tuple[str, ...]"
    granted_at_ms: int
    expires_at_ms: "int | None" = None
    revoked_at_ms: "int | None" = None

    def __post_init__(self) -> None:
        _check_id(self.consent_id, "consent_id_invalid", _ID_RE)
        _check_id(self.owner_id, "owner_id_invalid", _ID_RE)
        if not isinstance(self.kinds, tuple) or not self.kinds or not all(k in BINDABLE_KINDS for k in self.kinds):
            raise RegistryError("consent_kinds_invalid")
        _check_ms(self.granted_at_ms, "timestamp_invalid")
        if self.expires_at_ms is not None:
            _check_ms(self.expires_at_ms, "timestamp_invalid")
            if self.expires_at_ms < self.granted_at_ms:
                raise RegistryError("consent_expiry_before_grant")
        if self.revoked_at_ms is not None:
            _check_ms(self.revoked_at_ms, "timestamp_invalid")
            if self.revoked_at_ms < self.granted_at_ms:
                raise RegistryError("consent_revoke_before_grant")

    def covers(self, kind: str, *, now_ms: int) -> bool:
        """هل تغطي الموافقة النوع المطلوب في اللحظة المعطاة؟"""
        if kind not in self.kinds:
            return False
        if self.revoked_at_ms is not None and now_ms >= self.revoked_at_ms:
            return False
        if self.expires_at_ms is not None and now_ms >= self.expires_at_ms:
            return False
        return True

    def covers_at_all(self, kind: str) -> bool:
        return kind in self.kinds


@dataclass(frozen=True)
class BindingDecision:
    """قرار شرعية مجمّد: مسموح/مرفوض مع أسباب مرتبة قابلة للفحص."""

    allowed: bool
    reasons: "tuple[str, ...]" = ()

    @classmethod
    def ok(cls) -> "BindingDecision":
        return cls(allowed=True, reasons=("ok",))

    @classmethod
    def deny(cls, *reasons: str) -> "BindingDecision":
        return cls(allowed=False, reasons=tuple(reasons) or ("denied",))


@dataclass(frozen=True)
class LegitimacyPolicy:
    """سياسة الشرعية: مطابقة مالك حرفية، مصادر مسموحة، حساسية تتطلب موافقة."""

    allowed_sources: "frozenset[str]" = BINDING_ALLOWED_SOURCES
    sensitive_kinds: "frozenset[str]" = DEFAULT_SENSITIVE_KINDS
    require_consent_for_sensitive: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.allowed_sources, frozenset) or not self.allowed_sources:
            raise RegistryError("allowed_sources_invalid")
        if not self.allowed_sources <= BINDING_ALLOWED_SOURCES:
            raise RegistryError("allowed_sources_unknown", ",".join(sorted(self.allowed_sources - BINDING_ALLOWED_SOURCES))[:80])
        if not isinstance(self.sensitive_kinds, frozenset) or not self.sensitive_kinds <= BINDABLE_KINDS:
            raise RegistryError("sensitive_kinds_invalid")


def decide(
    profile_owner_id: str,
    memory: MemoryDescriptor,
    policy: LegitimacyPolicy,
    *,
    consent: "ConsentRecord | None" = None,
    now_ms: int,
) -> BindingDecision:
    """فحص الشرعية الكامل بترتيب صارم — أول فشل يُوقف ولا تُجمع تجاوزات لاحقة.

    ترتيب الفحص مقصود: صحة الملكية قبل المصدر قبل الموافقة قبل الطابع الزمني.
    """
    _check_id(profile_owner_id, "owner_id_invalid", _ID_RE)
    if not isinstance(memory, MemoryDescriptor):
        raise RegistryError("descriptor_not_object")
    if not isinstance(policy, LegitimacyPolicy):
        raise RegistryError("policy_not_object")
    _check_ms(now_ms, "timestamp_invalid")

    # 1) الملكية: مطابقة حرفية للمالك — لا أحرف بديلة ولا نطاقات فضفاضة.
    if memory.owner_id != profile_owner_id:
        return BindingDecision.deny("owner_mismatch")

    # 2) المصدر: فقط ما أعلنه المستخدم نفسه.
    if memory.source not in policy.allowed_sources:
        return BindingDecision.deny("source_blocked")

    # 3) الأنواع الحساسة تتطلب موافقة سارية تغطي النوع لصاحب الذاكرة نفسه.
    if memory.kind in policy.sensitive_kinds and policy.require_consent_for_sensitive:
        if consent is None:
            return BindingDecision.deny("consent_required")
        if consent.owner_id != memory.owner_id:
            return BindingDecision.deny("consent_owner_mismatch")
        if not consent.covers(memory.kind, now_ms=now_ms):
            if consent.revoked_at_ms is not None and now_ms >= consent.revoked_at_ms:
                return BindingDecision.deny("consent_revoked")
            if consent.expires_at_ms is not None and now_ms >= consent.expires_at_ms:
                return BindingDecision.deny("consent_expired")
            return BindingDecision.deny("consent_kind_not_covered")

    # 4) الطابع الزمني: ذاكرة منتهية لا تُربط.
    if memory.expires_at_ms is not None and now_ms >= memory.expires_at_ms:
        return BindingDecision.deny("memory_expired")

    return BindingDecision.ok()


@dataclass(frozen=True)
class BindingRecord:
    """سجل ربط مجمّد — يبقى في السجل للتوثيق حتى بعد إلغاء تنشيطه."""

    binding_id: str
    profile_id: str
    owner_id: str
    memory_id: str
    kind: str
    bound_at_ms: int
    consent_id: "str | None" = None
    active: bool = True

    def __post_init__(self) -> None:
        _check_id(self.binding_id, "binding_id_invalid", _MEMORY_ID_RE)
        _check_id(self.profile_id, "profile_id_invalid", _ID_RE)
        _check_id(self.owner_id, "owner_id_invalid", _ID_RE)
        _check_id(self.memory_id, "memory_id_invalid", _MEMORY_ID_RE)
        if self.kind not in BINDABLE_KINDS:
            raise RegistryError("kind_not_bindable", str(self.kind)[:40])
        _check_ms(self.bound_at_ms, "timestamp_invalid")
        if self.consent_id is not None:
            _check_id(self.consent_id, "consent_id_invalid", _ID_RE)
        if not isinstance(self.active, bool):
            raise RegistryError("active_invalid")


class ProfileBindingRegistry:
    """سجل روابط محدود: ربط مرفوض = استثناء بأسبابه؛ السحب يُلغي تنشيط الاعتمادية.

    عند الامتلاء يُرفض الربط بفشل مغلق — سجلات التوثيق لا تُطرد صامتة.
    ليست خيط-الآمان عمدًا (استهلاك مفرد-الخيط في طبقة التخصيص).
    """

    def __init__(self, *, max_bindings: int = 1_000, clock_ms=None) -> None:
        if isinstance(max_bindings, bool) or not isinstance(max_bindings, int) or not 1 <= max_bindings <= 100_000:
            raise RegistryError("max_bindings_invalid")
        self._max_bindings = max_bindings
        self._clock_ms = clock_ms or (lambda: 0)
        self._bindings: "dict[str, BindingRecord]" = {}
        self._counter = 0

    def bind(
        self,
        profile_id: str,
        memory: MemoryDescriptor,
        policy: LegitimacyPolicy,
        *,
        consent: "ConsentRecord | None" = None,
        at_ms: "int | None" = None,
    ) -> BindingRecord:
        """ربط بعد قرار شرعية إيجابي — الرفض يوقف كل شيء بأسبابه الكاملة."""
        if at_ms is None:
            at_ms = self._clock_ms()
        _check_ms(at_ms, "timestamp_invalid")
        if len(self._bindings) >= self._max_bindings:
            raise RegistryError("capacity_full")
        decision = decide(profile_id, memory, policy, consent=consent, now_ms=at_ms)
        if not decision.allowed:
            # الرفض بمَعنى الوثيقة: الاستثناء يحمل كل الأسباب القابلة للفحص.
            raise BindingDenied(decision.reasons[0], "،".join(decision.reasons[1:])[:80])

        # منع تكرار ربط نفس الذاكرة لنفس الملف الشخصي.
        for record in self._bindings.values():
            if record.profile_id == profile_id and record.memory_id == memory.memory_id:
                raise RegistryError("duplicate_binding", record.binding_id)

        self._counter += 1
        record = BindingRecord(
            binding_id="binding-{:06d}".format(self._counter),
            profile_id=profile_id,
            owner_id=memory.owner_id,
            memory_id=memory.memory_id,
            kind=memory.kind,
            bound_at_ms=at_ms,
            consent_id=consent.consent_id if consent is not None else None,
            active=True,
        )
        self._bindings[record.binding_id] = record
        return record

    def revoke_consent(self, consent_id: str, *, at_ms: "int | None" = None) -> int:
        """سحب موافقة: إلغاء تنشيط كل الربط المعتمدة عليها (تبقى للتوثيق)."""
        _check_id(consent_id, "consent_id_invalid", _ID_RE)
        if at_ms is None:
            at_ms = self._clock_ms()
        _check_ms(at_ms, "timestamp_invalid")
        affected = 0
        updated: "dict[str, BindingRecord]" = {}
        for key, record in self._bindings.items():
            if record.consent_id == consent_id and record.active:
                updated[key] = replace(record, active=False)
                affected += 1
            else:
                updated[key] = record
        self._bindings = updated
        return affected

    def unbind(self, binding_id: str) -> bool:
        """إلغاء تنشيط ربط واحد؛ يرفض المجهول — لا حذف صامت للتوثيق."""
        record = self._bindings.get(binding_id)
        if record is None:
            raise RegistryError("binding_unknown", str(binding_id)[:40])
        if not record.active:
            return False
        self._bindings[binding_id] = replace(record, active=False)
        return True

    def list_bindings(
        self,
        *,
        profile_id: "str | None" = None,
        owner_id: "str | None" = None,
        active_only: bool = False,
    ) -> "tuple[BindingRecord, ...]":
        """استعلام مفلتر مرتب زمنيًا (الأحدث أولًا ثم المعرّف استقرارًا)."""
        selected = [
            r
            for r in self._bindings.values()
            if (profile_id is None or r.profile_id == profile_id)
            and (owner_id is None or r.owner_id == owner_id)
            and (not active_only or r.active)
        ]
        selected.sort(key=lambda r: (-r.bound_at_ms, r.binding_id))
        return tuple(selected)

    def summary(self) -> "dict[str, Any]":
        rows = list(self._bindings.values())
        by_kind: "dict[str, int]" = {}
        for r in rows:
            by_kind[r.kind] = by_kind.get(r.kind, 0) + 1
        return {
            "total": len(rows),
            "active": sum(1 for r in rows if r.active),
            "by_kind": dict(sorted(by_kind.items())),
        }

    @property
    def size(self) -> int:
        return len(self._bindings)


def describe_decision(decision: BindingDecision) -> str:
    """وصف عربي حتمي لقرار الربط — للسجلات والمعاينات فقط، بلا أي I/O."""
    if not isinstance(decision, BindingDecision):
        raise RegistryError("decision_not_object")
    label = "مسموح بالربط" if decision.allowed else "مرفوض"
    reasons = "، ".join(decision.reasons)
    return "قرار الشرعية: {} ({})".format(label, reasons)

