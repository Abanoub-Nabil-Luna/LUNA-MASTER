# -*- coding: utf-8 -*-
"""مصافحة إصدارات بروتوكول الربط (توافق صريح).

الرفيق يعلن إصداره وقدراته، والخادم يقرر: متوافق/قديم/جديد،
مع مجموعة قدرات مشتركة (تقاطع) وسقف فروق إصدار.
"""

from __future__ import annotations

from dataclasses import dataclass, field

MIN_SUPPORTED_PROTOCOL = 2
MAX_SUPPORTED_PROTOCOL = 5
MAX_VERSION_GAP = 2

KNOWN_CAPABILITIES = frozenset({"attachments", "voice", "notifications", "sync", "presence"})


@dataclass(frozen=True)
class ClientHello:
    """ترحيب العميل: إصدار بروتوكول وقدرات معلنة."""

    protocol: int
    capabilities: frozenset[str] = field(default_factory=frozenset)
    app_version: str = ""

    def validate(self) -> None:
        if not (1 <= self.protocol <= 99):
            raise ValueError("إصدار بروتوكول خارج النطاق")
        unknown = self.capabilities - KNOWN_CAPABILITIES
        if unknown:
            raise ValueError("قدرات مجهولة: " + ", ".join(sorted(unknown)))


@dataclass(frozen=True)
class HandshakeResult:
    """نتيجة مصافحة: مقبول، رسالة عربية، قدرات مشتركة."""

    accepted: bool
    message: str
    shared_capabilities: frozenset[str]


class ProtocolHandshake:
    """مقرر مصافحة: نطاق إصدارات مدعوم + تقاطع قدرات."""

    def __init__(
        self,
        server_protocol: int = MAX_SUPPORTED_PROTOCOL,
        server_capabilities: frozenset[str] = frozenset(KNOWN_CAPABILITIES),
    ) -> None:
        if not (MIN_SUPPORTED_PROTOCOL <= server_protocol <= MAX_SUPPORTED_PROTOCOL):
            raise ValueError("إصدار الخادم خارج النطاق المدعوم")
        unknown = server_capabilities - KNOWN_CAPABILITIES
        if unknown:
            raise ValueError("قدرات خادم مجهولة: " + ", ".join(sorted(unknown)))
        self._server = server_protocol
        self._caps = server_capabilities

    def negotiate(self, hello: ClientHello) -> HandshakeResult:
        """قرار توافق: نطاق + فرق إصدار + تقاطع قدرات (قد يكون فارغًا)."""
        hello.validate()
        if hello.protocol < MIN_SUPPORTED_PROTOCOL:
            return HandshakeResult(False, "إصدار العميل أقدم من المدعوم؛ حدّث التطبيق", frozenset())
        if hello.protocol > MAX_SUPPORTED_PROTOCOL:
            return HandshakeResult(False, "إصدار العميل أحدث من مدعوم؛ حدّث الخادم", frozenset())
        gap = abs(self._server - hello.protocol)
        if gap > MAX_VERSION_GAP:
            return HandshakeResult(False, "فرق الإصدار كبير جدًا (" + str(gap) + ")", frozenset())
        shared = hello.capabilities & self._caps
        if not shared:
            return HandshakeResult(False, "لا قدرات مشتركة على الإطلاق", frozenset())
        msg = "متوافق: بروتوكول %d، قدرات مشتركة: %d" % (hello.protocol, len(shared))
        return HandshakeResult(True, msg, shared)

    def server_caps(self) -> frozenset[str]:
        return self._caps
