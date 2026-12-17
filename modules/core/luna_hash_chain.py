"""Hash-chained state journal with tamper detection (pure, bounded).

An append-only journal where every entry commits to the previous one:
entry_digest = SHA-256(prev_digest + kind + payload). أي تعديل بأثر رجعي
في أي إدخال يكسر السلسلة من نقطة العبث حتى النهاية، وverify يعيد أول
موضع مكسور بدقة. لا قرص ولا شبكة — سلسلة ذاكرة صرفة لسجلات الحالة.

Design:
- JournalEntry مجمّدة: رقم متسلسل، نوع ضمن معجم، حمولة نصية، طابع، بصمة؛
- HashChain.append: النوع يجب أن يكون ضمن المعجم، والحمولة ضمن السقف؛
- verify(): يعيد (سليم؟، أول موضع مكسور أو None) — فحص كامل من الجذر؛
- snapshot()/render_chain: حالة وأسطر عربية حتمية.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

# حدود ومعجم صريح.
_MAX_ENTRIES = 2000
_MAX_PAYLOAD = 20_000
_MAX_KIND = 60
_GENESIS_DIGEST = "0" * 64

_ALLOWED_KINDS = ("state_snapshot", "approval", "export", "rollback", "note")


class HashChainError(ValueError):
    """خطأ استخدام السلسلة: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def entry_digest(prev_digest: str, kind: str, payload: str, at_ms: int) -> str:
    """بصمة إدخال: تربط السلسلة بما قبلها والحمولة والزمن."""
    material = prev_digest + "|" + kind + "|" + payload + "|" + str(at_ms)
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class JournalEntry:
    """إدخال سجل واحد: رقم، نوع، حمولة، زمن، وبصمة سلسلة."""

    index: int
    kind: str
    payload: str
    at_ms: int
    digest: str


class HashChain:
    """سجل حالات متسلسل: إلحاق فقط، وتحقق يكشف أي عبث."""

    def __init__(self) -> None:
        self._entries: list[JournalEntry] = []

    # -- الإلحاق ----------------------------------------------------------------

    def append(self, kind: str, payload: str, at_ms: int) -> JournalEntry:
        """يلحق إدخالًا جديدًا بسلسلة محكومة بالنوع والسقف."""
        if kind not in _ALLOWED_KINDS:
            raise HashChainError("kind_invalid", "نوع الإدخال خارج المعجم المسموح")
        if not isinstance(payload, str) or not payload:
            raise HashChainError("payload_invalid", "الحمولة يجب أن تكون نصًا غير فارغ")
        if len(payload) > _MAX_PAYLOAD:
            raise HashChainError("payload_too_long", "الحمولة أطول من السقف: " + str(_MAX_PAYLOAD))
        if not isinstance(at_ms, int) or isinstance(at_ms, bool) or at_ms < 0:
            raise HashChainError("time_invalid", "الطابع الزمني يجب أن يكون عددًا صحيحًا غير سالب")
        if len(self._entries) >= _MAX_ENTRIES:
            raise HashChainError("capacity_full", "سقف الإدخالات ممتلئ: " + str(_MAX_ENTRIES))
        prev = self._entries[-1].digest if self._entries else _GENESIS_DIGEST
        digest = entry_digest(prev, kind, payload, at_ms)
        entry = JournalEntry(index=len(self._entries), kind=kind, payload=payload, at_ms=at_ms, digest=digest)
        self._entries.append(entry)
        return entry

    # -- القراءة ----------------------------------------------------------------

    def __len__(self) -> int:
        return len(self._entries)

    def entries(self) -> tuple[JournalEntry, ...]:
        """إدخالات السلسلة بترتيبها."""
        return tuple(self._entries)

    def head_digest(self) -> str:
        """بصمة رأس السلسلة (جذر التوليد إن كانت فارغة)."""
        return self._entries[-1].digest if self._entries else _GENESIS_DIGEST

    # -- التحقق -----------------------------------------------------------------

    def verify(self) -> tuple[bool, int | None]:
        """يفحص السلسلة كاملة؛ يعيد أول موضع مكسور بدقة أو None إن سلمت."""
        prev = _GENESIS_DIGEST
        for entry in self._entries:
            expected = entry_digest(prev, entry.kind, entry.payload, entry.at_ms)
            if expected != entry.digest:
                return (False, entry.index)
            prev = entry.digest
        return (True, None)


def render_chain(chain: HashChain) -> str:
    """يرندر السلسلة عربيًا بشكل حتمي مع حكم التحقق."""
    if not isinstance(chain, HashChain):
        raise HashChainError("chain_invalid", "المُرندَر يجب أن يكون HashChain")
    healthy, broken_at = chain.verify()
    verdict = "سليمة" if healthy else "مكسورة عند: " + str(broken_at)
    lines = ["سلسلة الحالة — إدخالات: " + str(len(chain)) + " | الحكم: " + verdict]
    for entry in chain.entries():
        lines.append("- [" + str(entry.index) + "] " + entry.kind + " @ " + str(entry.at_ms))
    return "\n".join(lines)


__all__ = [
    "HashChainError",
    "JournalEntry",
    "HashChain",
    "entry_digest",
    "render_chain",
]
