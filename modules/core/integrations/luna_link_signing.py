"""Link signing and anti-replay protocol for LUNA <-> Android bridge commands.

System #6 (secure_startup) audit gap: "طلب Android signing + nonce/sequence لمنع replay".
This module is a standalone, transport-agnostic protocol: canonical request
signing with HMAC-SHA256, timestamp skew windows, strictly-increasing sequence
numbers, and a bounded LRU nonce cache. It performs no network I/O so the
integration layer can adopt it without coupling to any socket/web stack.

The existing loky_link_security.py in this package covers transport-level
checks; this file intentionally neither imports nor modifies it.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any, Mapping

__all__ = [
    "CANONICAL_VERSION",
    "DEFAULT_MAX_SKEW_MS",
    "DEFAULT_NONCE_CACHE_SIZE",
    "MAX_BODY_SHA_LENGTH",
    "MAX_METHOD_LENGTH",
    "MAX_NONCE_LENGTH",
    "MAX_PATH_LENGTH",
    "MIN_SESSION_KEY_LENGTH",
    "NonceError",
    "ReplayGuard",
    "SessionKeyError",
    "SigningError",
    "Verdict",
    "canonical_request_bytes",
    "compute_request_signature",
    "new_nonce",
    "new_session_key",
    "sign_request",
    "verify_body",
    "verify_request",
]

# إصدار القانون التوقيعي: أي تغيير في الصيغة يرفع الرقم ويكسر التوافق عمدًا.
CANONICAL_VERSION = "LNS1"

DEFAULT_MAX_SKEW_MS = 120_000          # نافذة انحراف الساعة الافتراضية (دقيقتان).
DEFAULT_NONCE_CACHE_SIZE = 4_096       # سعة ذاكرة الـ nonce (LRU).
MIN_SESSION_KEY_LENGTH = 32            # مفتاح جلسة بحد أدنى 256 بت.
MAX_SESSION_KEY_LENGTH = 4_096
MAX_METHOD_LENGTH = 16
MAX_PATH_LENGTH = 2_048
MAX_NONCE_LENGTH = 128
MAX_BODY_SHA_LENGTH = 64
_MAX_TIMESTAMP = 2 ** 53               # سقف صارم لطابع زمني بصيغة int.
_MAX_SEQUENCE = 2 ** 53

_METHOD_RE = re.compile(r"^[A-Z]{1,16}$")
_PATH_RE = re.compile(r"^/[A-Za-z0-9._~!$&'()*+,;=:@%/\-]{0,2047}$")
_NONCE_RE = re.compile(r"^[A-Za-z0-9._\-]{1,128}$")
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")

_ENVELOPE_KEYS = frozenset(
    {"version", "method", "path", "body_sha256", "timestamp_ms", "sequence", "nonce", "signature"}
)


class SigningError(ValueError):
    """خطأ إدخال في التوقيع مع رمز سبب قابل للفحص."""

    def __init__(self, reason: str, detail: str = "") -> None:
        # الرسالة تحمل الرمز أولًا حتى تظل السجلات قابلة للفلترة.
        super().__init__(f"{reason}" + (f": {detail}" if detail else ""))
        self.reason = reason


NonceError = SigningError
SessionKeyError = SigningError


@dataclass(frozen=True)
class Verdict:
    """قرار تحقق مجمّد: مسموح/مرفوض مع أسباب مرتبة قابلة للفحص."""

    allowed: bool
    reasons: tuple[str, ...] = ()

    @classmethod
    def ok(cls) -> "Verdict":
        return cls(allowed=True, reasons=("ok",))

    @classmethod
    def deny(cls, *reasons: str) -> "Verdict":
        return cls(allowed=False, reasons=tuple(reasons) or ("denied",))


def new_session_key() -> bytes:
    """مفتاح جلسة عشوائي آمن بحجم 256 بت."""
    return secrets.token_bytes(32)


def new_nonce() -> str:
    """nonce عشوائي بصيغة hex يمر تحقق الصيغة دائمًا."""
    return secrets.token_hex(16)


def _validate_session_key(session_key: bytes) -> None:
    if not isinstance(session_key, (bytes, bytearray)):
        raise SessionKeyError("session_key_not_bytes")
    if not MIN_SESSION_KEY_LENGTH <= len(session_key) <= MAX_SESSION_KEY_LENGTH:
        raise SessionKeyError("session_key_length_invalid")


def canonical_request_bytes(
    method: str,
    path: str,
    body_sha256: str,
    timestamp_ms: int,
    sequence: int,
    nonce: str,
) -> bytes:
    """القانون التوقيعي الحتمي: VERSION|METHOD|PATH|BODY_SHA|TS|SEQ|NONCE."""
    return "|".join(
        (
            CANONICAL_VERSION,
            method,
            path,
            body_sha256,
            str(timestamp_ms),
            str(sequence),
            nonce,
        )
    ).encode("utf-8")


def compute_request_signature(session_key: bytes, canonical: bytes) -> str:
    """HMAC-SHA256 بصيغة hex صغيرة — المقارنة لاحقًا بزمن ثابت فقط."""
    return hmac.new(session_key, canonical, hashlib.sha256).hexdigest()


def validate_envelope_fields(
    method: str,
    path: str,
    body_sha256: str,
    timestamp_ms: int,
    sequence: int,
    nonce: str,
) -> tuple[str, ...]:
    """فحص الصيغة الصارم لكل حقل — يعيد أسباب الفشل (فارغة = سليم)."""
    reasons: list[str] = []
    if not isinstance(method, str) or not _METHOD_RE.match(method):
        reasons.append("method_invalid")
    if not isinstance(path, str) or not _PATH_RE.match(path):
        reasons.append("path_invalid")
    if not isinstance(body_sha256, str) or not _HEX64_RE.match(body_sha256):
        reasons.append("body_sha_invalid")
    if isinstance(timestamp_ms, bool) or not isinstance(timestamp_ms, int) or not 0 <= timestamp_ms <= _MAX_TIMESTAMP:
        reasons.append("timestamp_invalid")
    if isinstance(sequence, bool) or not isinstance(sequence, int) or not 1 <= sequence <= _MAX_SEQUENCE:
        reasons.append("sequence_invalid")
    if not isinstance(nonce, str) or not _NONCE_RE.match(nonce):
        reasons.append("nonce_invalid")
    return tuple(reasons)


def sign_request(
    session_key: bytes,
    method: str,
    path: str,
    body: bytes = b"",
    *,
    timestamp_ms: int | None = None,
    sequence: int = 1,
    nonce: str | None = None,
) -> dict[str, Any]:
    """يبني مغلف طلب موقّع كاملًا من الحقول الخام.

    timestamp_ms الافتراضي من ساعة الحائط الحالية؛ nonce يولَّد تلقائيًا إن غاب.
    """
    _validate_session_key(session_key)
    if not isinstance(body, (bytes, bytearray)):
        raise SigningError("body_not_bytes")
    if timestamp_ms is None:
        timestamp_ms = int(time.time() * 1000)
    if isinstance(timestamp_ms, bool) or not isinstance(timestamp_ms, int):
        raise SigningError("timestamp_invalid")
    if nonce is None:
        nonce = new_nonce()
    body_sha = hashlib.sha256(body).hexdigest()
    reasons = validate_envelope_fields(method, path, body_sha, timestamp_ms, sequence, nonce)
    if reasons:
        # أول سبب يكفي كرمز خطأ واضح.
        raise SigningError(reasons[0])
    canonical = canonical_request_bytes(method, path, body_sha, timestamp_ms, sequence, nonce)
    return {
        "version": CANONICAL_VERSION,
        "method": method,
        "path": path,
        "body_sha256": body_sha,
        "timestamp_ms": timestamp_ms,
        "sequence": sequence,
        "nonce": nonce,
        "signature": compute_request_signature(session_key, canonical),
    }


def _coerce_envelope(envelope: Mapping[str, Any]) -> tuple[tuple[str, ...], dict[str, Any]]:
    """فك المغلف إلى حقول مصدّقة — يرفض المفاتيح الزائدة (فشل مغلق)."""
    if not isinstance(envelope, Mapping):
        return ("envelope_not_object",), {}
    extra = set(envelope.keys()) - _ENVELOPE_KEYS
    if extra:
        return ("envelope_extra_keys",), {}
    missing = _ENVELOPE_KEYS - set(envelope.keys())
    if missing:
        return ("envelope_missing_keys",), {}
    version = envelope["version"]
    if version != CANONICAL_VERSION:
        return ("version_unsupported",), {}
    # فحص الصيغة هنا (لا في المتصلين) يغلق ثغرة انقلاب النوع: قيم مثل
    # sequence="5" تُنتج قانونًا متطابقًا فتخطّى التوقيع ثم تكسر المقارنات
    # الرقمية في الحارس — تُرفض الآن صراحةً قبل أي استخدام.
    field_reasons = validate_envelope_fields(
        envelope["method"],
        envelope["path"],
        envelope["body_sha256"],
        envelope["timestamp_ms"],
        envelope["sequence"],
        envelope["nonce"],
    )
    if field_reasons:
        return (field_reasons[0],), {}
    return (), dict(envelope)


def verify_body(envelope: Mapping[str, Any], body: bytes) -> bool:
    """تحقق اختياري من نص الطلب الخام مقابل بصمته داخل المغلف الموقّع."""
    sha = envelope.get("body_sha256") if isinstance(envelope, Mapping) else None
    if not isinstance(sha, str):
        return False
    if not isinstance(body, (bytes, bytearray)):
        return False
    return hmac.compare_digest(hashlib.sha256(bytes(body)).hexdigest(), sha)


class ReplayGuard:
    """حارس إعادة الإيقاع: انحراف زمني + تتابع صارم + ذاكرة nonce محدودة.

    الحالة تتقدم فقط عندما تجتاز جميع الفحوص (fail-closed): الطلب المرفوض
    لا يغيّر لا التتابع ولا ذاكرة الـ nonce، فلا يمكن استخدام رفض هجومي
    لتسميم الحالة أو حجب طلبات شرعية لاحقة.
    ليست خيط-الآمان عمدًا: استهلاكها مفرد-الخيط في طبقة الجسر.
    """

    def __init__(
        self,
        *,
        max_skew_ms: int = DEFAULT_MAX_SKEW_MS,
        nonce_cache_size: int = DEFAULT_NONCE_CACHE_SIZE,
        now_ms_fn: "callable | None" = None,
    ) -> None:
        if not isinstance(max_skew_ms, int) or isinstance(max_skew_ms, bool) or max_skew_ms <= 0:
            raise ValueError("max_skew_ms_invalid")
        if not isinstance(nonce_cache_size, int) or isinstance(nonce_cache_size, bool) or nonce_cache_size <= 0:
            raise ValueError("nonce_cache_size_invalid")
        self._max_skew_ms = max_skew_ms
        self._nonce_cache_size = nonce_cache_size
        self._now_ms_fn = now_ms_fn or (lambda: int(time.time() * 1000))
        self._last_sequence = 0
        self._nonces: "OrderedDict[str, None]" = OrderedDict()

    # -- فحوص بلا حالة ---------------------------------------------------

    def check_skew(self, timestamp_ms: int, *, now_ms: int | None = None) -> Verdict:
        now = self._now_ms_fn() if now_ms is None else now_ms
        delta = abs(now - timestamp_ms)
        if delta > self._max_skew_ms:
            # التمييز بين قديم ومستقبلي يسهّل تشخيص انحراف ساعة الجهاز.
            return Verdict.deny("timestamp_too_old" if now > timestamp_ms else "timestamp_too_new")
        return Verdict.ok()

    # -- فحص الحالة الكامل ----------------------------------------------

    def verify(self, envelope: Mapping[str, Any], *, now_ms: int | None = None) -> Verdict:
        """فحص مغلف مصدّق التوقيع؛ يثبّت الحالة فقط عند القبول الكامل."""
        shape_reasons, fields = _coerce_envelope(envelope)
        if shape_reasons:
            return Verdict.deny(*shape_reasons)
        timestamp_ms = fields["timestamp_ms"]
        sequence = fields["sequence"]
        nonce = fields["nonce"]

        skew = self.check_skew(timestamp_ms, now_ms=now_ms)
        if not skew.allowed:
            return skew

        # التتابع الصارم: أي تسلسل <= آخر مقبول هو إعادة أو تراجع.
        if sequence <= self._last_sequence:
            return Verdict.deny("sequence_replayed")

        # الـ nonce داخل ذاكرة LRU المحدودة يعني إعادة صرفة.
        if nonce in self._nonces:
            return Verdict.deny("nonce_replayed")

        # القبول: تثبيت الحالة مع طرد أقدم nonce عند الامتلاء.
        self._last_sequence = sequence
        self._nonces[nonce] = None
        self._nonces.move_to_end(nonce)
        while len(self._nonces) > self._nonce_cache_size:
            self._nonces.popitem(last=False)
        return Verdict.ok()

    # -- قراءة حالة للتشخيص فقط -----------------------------------------

    @property
    def last_sequence(self) -> int:
        return self._last_sequence

    @property
    def nonce_count(self) -> int:
        return len(self._nonces)


def verify_request(
    session_key: bytes,
    envelope: Mapping[str, Any],
    guard: ReplayGuard,
    *,
    now_ms: int | None = None,
    body: bytes | None = None,
) -> Verdict:
    """التحقق الكامل: صيغة <- توقيع (زمن ثابت) <- حارس الإعادة.

    فحص التوقيع يسبق الحارس عمدًا: مغلف بتوقيع فاسد لا يجب أن يحرّك
    حالة مكافحة الإعادة ولو كانت حقوله سليمة الشكل.
    """
    _validate_session_key(session_key)
    if not isinstance(guard, ReplayGuard):
        raise SigningError("guard_invalid")

    shape_reasons, fields = _coerce_envelope(envelope)
    if shape_reasons:
        return Verdict.deny(*shape_reasons)

    canonical = canonical_request_bytes(
        fields["method"],
        fields["path"],
        fields["body_sha256"],
        fields["timestamp_ms"],
        fields["sequence"],
        fields["nonce"],
    )
    expected = compute_request_signature(session_key, canonical)
    provided = fields["signature"]
    if not isinstance(provided, str) or not hmac.compare_digest(expected, provided):
        return Verdict.deny("signature_invalid")

    if body is not None and not verify_body(envelope, body):
        return Verdict.deny("body_mismatch")

    return guard.verify(envelope, now_ms=now_ms)

