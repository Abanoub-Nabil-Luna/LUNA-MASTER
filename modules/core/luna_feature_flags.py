"""Feature-flag registry with expiry and an audit trail (bounded, fail-closed).

A pure registry for typed feature flags: every flag has an explicit owner rule
(من فعّله ولماذا)، اختياريًا تاريخ انتهاء صلاحية بعده يُقيَّم الراية كمعطلة
لسبب موثق، وسجل تدقيق مقيّد يمكن عرضه حتميًا. لا قراءة بيئة ولا ملفات —
القرارات تأتي من المستدعي صراحةً.

Design:
- FlagSpec مجمّدة: اسم بنمط صارم، وصف، انتهاء اختياري بالمللي؛
- enable/disable تتحقق من الممثل والسبب (غير فارغين) وتكتب سطر تدقيق؛
- evaluate(name, now_ms) يعيد (مسموح، سبب) — راية منتهية تُقيَّم معطلة
  بسبب flag_expired، والراية المجهولة ترفع خطأ برمز واضح؛
- سجل التدقيق مقيّد بسقف ويُعرض الأحدث أولًا بترتيب حتمي؛
- snapshot()/render_flags: عرض عربي حتمي.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# حدود ومعجم صريح.
_MAX_FLAGS = 300
_MAX_AUDIT = 200
_MAX_REASON = 200
_MAX_ACTOR = 80
_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]{2,63}$")

_REASON_ENABLED = "flag_enabled"
_REASON_DISABLED = "flag_disabled"
_REASON_EXPIRED = "flag_expired"


class FlagRegistryError(ValueError):
    """خطأ استخدام سجل الرايات: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class FlagSpec:
    """راية واحدة: اسم، وصف، وانتهاء اختياري بالمللي (0 = بلا انتهاء)."""

    name: str
    description: str
    expires_at_ms: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not _NAME_PATTERN.match(self.name):
            raise FlagRegistryError("name_invalid", "اسم الراية يجب أن يطابق النمط " + _NAME_PATTERN.pattern)
        if not isinstance(self.description, str) or not self.description.strip():
            raise FlagRegistryError("description_invalid", "وصف الراية يجب أن يكون نصًا غير فارغ")
        if not isinstance(self.expires_at_ms, int) or isinstance(self.expires_at_ms, bool) or self.expires_at_ms < 0:
            raise FlagRegistryError("expiry_invalid", "الانتهاء يجب أن يكون عدد مللي غير سالب (0 = بلا انتهاء)")


@dataclass(frozen=True)
class AuditEntry:
    """سطر تدقيق واحد: من غيّر أي راية إلى أي حالة ولماذا ومتى."""

    flag: str
    action: str
    actor: str
    reason: str
    at_ms: int


@dataclass(frozen=True)
class FlagState:
    """حالة راية داخل السجل: منشّطة أو معطلة مع انتهاء اختياري."""

    spec: FlagSpec
    enabled: bool = False


@dataclass
class _AuditLog:
    """سجل تدقيق مقيّد: الأحدث أولًا عند العرض."""

    entries: list[AuditEntry] = field(default_factory=list)

    def append(self, entry: AuditEntry) -> None:
        self.entries.insert(0, entry)
        if len(self.entries) > _MAX_AUDIT:
            del self.entries[_MAX_AUDIT:]

    def recent(self) -> tuple[AuditEntry, ...]:
        return tuple(self.entries)


class FlagRegistry:
    """سجل رايات: تسجيل، تفعيل/تعطيل موثق، وتقييم بوعي الانتهاء."""

    def __init__(self) -> None:
        self._flags: dict[str, FlagState] = {}
        self._audit = _AuditLog()

    # -- التسجيل ---------------------------------------------------------------

    def register(self, spec: FlagSpec, at_ms: int = 0) -> None:
        """يسجل راية جديدة؛ التكرار والتجاوز للسقف يرفعان خطأ صريحًا."""
        if not isinstance(spec, FlagSpec):
            raise FlagRegistryError("spec_invalid", "الراية يجب أن تكون FlagSpec")
        if spec.name in self._flags:
            raise FlagRegistryError("flag_duplicate", "الراية مسجلة سابقًا: " + spec.name)
        if not isinstance(at_ms, int) or isinstance(at_ms, bool) or at_ms < 0:
            raise FlagRegistryError("time_invalid", "الطابع الزمني يجب أن يكون عددًا صحيحًا غير سالب")
        if len(self._flags) >= _MAX_FLAGS:
            raise FlagRegistryError("capacity_full", "سقف الرايات ممتلئ: " + str(_MAX_FLAGS))
        self._flags[spec.name] = FlagState(spec=spec)
        self._audit.append(AuditEntry(
            flag=spec.name, action="registered", actor="system", reason="registered", at_ms=at_ms,
        ))

    # -- التغيير ----------------------------------------------------------------

    def set_enabled(self, name: str, enabled: bool, actor: str, reason: str, at_ms: int) -> None:
        """يفعّل أو يعطل راية مسجلة بتوثيق كامل: ممثل وسبب وطابع."""
        state = self._flags.get(name)
        if state is None:
            raise FlagRegistryError("flag_unknown", "لا راية بهذا الاسم: " + name)
        if not isinstance(actor, str) or not actor.strip() or len(actor) > _MAX_ACTOR:
            raise FlagRegistryError("actor_invalid", "الممثل يجب أن يكون نصًا غير فارغ ضمن السقف")
        if not isinstance(reason, str) or not reason.strip() or len(reason) > _MAX_REASON:
            raise FlagRegistryError("reason_invalid", "السبب يجب أن يكون نصًا غير فارغ ضمن السقف")
        if not isinstance(enabled, bool):
            raise FlagRegistryError("enabled_invalid", "الحالة يجب أن تكون منطقية")
        self._flags[name] = FlagState(spec=state.spec, enabled=enabled)
        self._audit.append(AuditEntry(
            flag=name,
            action="enabled" if enabled else "disabled",
            actor=actor.strip(),
            reason=reason.strip(),
            at_ms=at_ms,
        ))

    # -- التقييم ----------------------------------------------------------------

    def evaluate(self, name: str, now_ms: int) -> tuple[bool, str]:
        """يقيّم راية عند زمن معين: الراية المنتهية تُعامل كمعطلة بسبب موثق."""
        state = self._flags.get(name)
        if state is None:
            raise FlagRegistryError("flag_unknown", "لا راية بهذا الاسم: " + name)
        if not isinstance(now_ms, int) or isinstance(now_ms, bool) or now_ms < 0:
            raise FlagRegistryError("time_invalid", "الطابع الزمني يجب أن يكون عددًا صحيحًا غير سالب")
        expires = state.spec.expires_at_ms
        if expires and now_ms >= expires:
            return (False, _REASON_EXPIRED)
        if state.enabled:
            return (True, _REASON_ENABLED)
        return (False, _REASON_DISABLED)

    def is_enabled(self, name: str, now_ms: int) -> bool:
        """اختصار تقييم منطقي."""
        return self.evaluate(name, now_ms)[0]

    # -- الحالة -----------------------------------------------------------------

    def snapshot(self) -> dict[str, bool]:
        """حالة كل الرايات بترتيب أسماء حتمي."""
        return {name: self._flags[name].enabled for name in sorted(self._flags)}

    def audit_trail(self) -> tuple[AuditEntry, ...]:
        """أسطر التدقيق الأحدث أولًا (مقيّدة بالسقف)."""
        return self._audit.recent()

    def __len__(self) -> int:
        return len(self._flags)


def render_flags(registry: FlagRegistry) -> str:
    """يرندر الرايات عربيًا بترتيب أسماء حتمي."""
    if not isinstance(registry, FlagRegistry):
        raise FlagRegistryError("registry_invalid", "المُرندَر يجب أن يكون FlagRegistry")
    lines = ["الرايات — العدد: " + str(len(registry))]
    for name, enabled in registry.snapshot().items():
        lines.append("- " + name + ": " + ("مفعّلة" if enabled else "معطلة"))
    return "\n".join(lines)


__all__ = [
    "FlagSpec",
    "AuditEntry",
    "FlagState",
    "FlagRegistryError",
    "FlagRegistry",
    "render_flags",
]
