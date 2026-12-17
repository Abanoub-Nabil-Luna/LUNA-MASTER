# -*- coding: utf-8 -*-
"""سجل تدقيق قرارات الخادم المحلي (محلي صرف).

كل قرار أمني/خصوصية يُسجل: (الفعل، الفاعل، القرار، السبب)
بطوابع، سجل محصور، استعلام بفاعل أو بالفعل، وتصدير نصي.
بلا أسرار في المحتوى — قيم مجزأة عند الحاجة.
"""

from __future__ import annotations

from dataclasses import dataclass

_MAX_LOG = 300

ACTIONS = frozenset({
    "pair_granted", "pair_denied", "token_revoked",
    "consent_granted", "consent_denied", "consent_revoked",
    "upload_accepted", "upload_rejected", "quota_blocked",
})


@dataclass(frozen=True)
class AuditEntry:
    """بند تدقيق: زمن، فعل، فاعل، قرار، سبب قصير."""

    at: float
    action: str
    actor: str
    decision: str
    reason: str


class AuditLog:
    """سجل تدقيق محصور باستعلامات بسيطة."""

    def __init__(self, max_entries: int = _MAX_LOG) -> None:
        if max_entries <= 0:
            raise ValueError("سقف سجل غير صالح")
        self._max = max_entries
        self._entries: list[AuditEntry] = []

    def record(self, at: float, action: str, actor: str, decision: str, reason: str = "") -> AuditEntry:
        """تسجيل قرار: الفعل من القائمة المعروفة فقط."""
        if action not in ACTIONS:
            raise ValueError("فعل تدقيق غير معروف: " + action)
        if not actor:
            raise ValueError("فاعل فارغ")
        if len(reason) > 120:
            reason = reason[:117] + "…"
        e = AuditEntry(at, action, actor, decision, reason)
        self._entries.append(e)
        while len(self._entries) > self._max:
            self._entries.pop(0)
        return e

    def by_actor(self, actor: str) -> list[AuditEntry]:
        return [e for e in self._entries if e.actor == actor]

    def by_action(self, action: str) -> list[AuditEntry]:
        if action not in ACTIONS:
            raise ValueError("فعل غير معروف")
        return [e for e in self._entries if e.action == action]

    def denials(self) -> list[AuditEntry]:
        """القرارات الرافضة (decision يبدأ بـ deny/reject)."""
        return [e for e in self._entries if e.decision.startswith(("deny", "reject"))]

    def export_text(self, limit: int = 50) -> str:
        """تصدير نصي للأحدث: زمن|فعل|فاعل|قرار."""
        if limit <= 0:
            return ""
        lines = []
        for e in self._entries[-limit:]:
            lines.append("%.0f|%s|%s|%s" % (e.at, e.action, e.actor, e.decision))
        return "\n".join(lines)

    def size(self) -> int:
        return len(self._entries)

    def clear(self) -> None:
        self._entries.clear()
