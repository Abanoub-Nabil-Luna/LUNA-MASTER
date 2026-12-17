# -*- coding: utf-8 -*-
"""طبقة بروتوكول Android النقية: توقيع طلبات + نونس/تسلسل ضد الإعادة — نظام #6.

تكمل هذه الوحدة البند الناقص في سجل التدقيق: «طلب Android signing +
nonce/sequence لمنع replay». جهة الخادم (التحقق من طلبات الهاتف) موجودة في
«modules/core/integrations/loky_link_security.py» وتُعاد استخدامها كما هي؛
هذه الطبقة تكمل الصورة من جهة العميل وتضيف الاتجاه المعاكس:

- بناء طلب موقَّع متوافق سلكيًا مع LinkSecurity.verify_request: نفس الترويسات
  الخمس، نفس النص القانوني، وتوقيع HMAC-SHA256 على ستة أسطر.
- مخصص تسلسل رتيب لكل جلسة مع إعادة مزامنة آمنة (لا يرجع للخلف أبدًا).
- تدوير مفاتيح من جهة العميل بنفس دلالات مهلة المفتاح السابق على الخادم.
- ردود موقَّعة من الخادم (اتجاه جديد في البروتوكول): نص قانوني مميز بوسم
  اتجاه، ربط إلزامي بنونس الطلب الأصلي، وحارس إعادة ReplayGuard مستقل
  على جهة العميل (نونس الرد + تسلسل الرد لكل خادم).
- طبقة نقية بالكامل: بلا مقابس ولا HTTP — مدخلات ومخرجات بيانات فقط،
  قابلة للاختبار 100% بلا شبكة.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass
from typing import Any, Callable, Mapping, MutableMapping

try:
    from modules.core.integrations.loky_link_security import (
        ReplayGuard,
        SIGN_HEADER,
        SIGN_KEY_HEADER,
        SIGN_NONCE_HEADER,
        SIGN_SEQ_HEADER,
        SIGN_TS_HEADER,
        TIMESTAMP_WINDOW,
        body_digest,
        sign_request,
    )
except ImportError:  # pragma: no cover - استيراد مسطح تاريخي
    from loky_link_security import (  # type: ignore[no-redef]
        ReplayGuard,
        SIGN_HEADER,
        SIGN_KEY_HEADER,
        SIGN_NONCE_HEADER,
        SIGN_SEQ_HEADER,
        SIGN_TS_HEADER,
        TIMESTAMP_WINDOW,
        body_digest,
        sign_request,
    )

__all__ = [
    "MAX_PROTOCOL_BODY_BYTES", "MAX_NONCE_CHARS", "DEFAULT_SERVER_DEVICE_ID",
    "RESPONSE_PROTOCOL_TAG",
    "RESPONSE_KEY_ID_FIELD", "RESPONSE_TS_FIELD", "RESPONSE_NONCE_FIELD",
    "RESPONSE_SEQ_FIELD", "RESPONSE_SIGNATURE_FIELD", "RESPONSE_REQUEST_NONCE_FIELD",
    "RESPONSE_BODY_SHA_FIELD", "RESPONSE_STATUS_FIELD",
    "AndroidProtocolError", "ProtocolClientConfig", "SequenceTracker",
    "AndroidRequestSigner", "ProtocolRequest", "ProtocolVerdict",
    "AndroidProtocolSession", "response_canonical_string", "sign_response",
    "build_server_response",
]

MAX_PROTOCOL_BODY_BYTES = 256 * 1024
MAX_NONCE_CHARS = 128
DEFAULT_SERVER_DEVICE_ID = "pc"
RESPONSE_PROTOCOL_TAG = "VEIO-RESPONSE-V1"

# حقول مغلف الرد الموقَّع (مفاتيح قاموس ثابتة عبر السلك).
RESPONSE_KEY_ID_FIELD = "key_id"
RESPONSE_TS_FIELD = "timestamp"
RESPONSE_NONCE_FIELD = "nonce"
RESPONSE_SEQ_FIELD = "sequence"
RESPONSE_SIGNATURE_FIELD = "signature"
RESPONSE_REQUEST_NONCE_FIELD = "request_nonce"
RESPONSE_BODY_SHA_FIELD = "body_sha256"
RESPONSE_STATUS_FIELD = "status"


class AndroidProtocolError(RuntimeError):
    """خطأ في بناء رسالة البروتوكول أو في معطياتها."""


def response_canonical_string(method: str, path: str, timestamp: str, nonce: str,
                              sequence: str, body_sha256: str, request_nonce: str) -> str:
    """النص القانوني لرد الخادم: وسم اتجاه صريح + ربط بنونس الطلب الأصلي."""
    return chr(10).join([
        RESPONSE_PROTOCOL_TAG,
        str(method).upper(),
        str(path),
        str(timestamp),
        str(nonce),
        str(sequence),
        str(body_sha256),
        str(request_nonce),
    ])


def sign_response(key: str, *, method: str, path: str, timestamp: str, nonce: str,
                  sequence: str, body: bytes, request_nonce: str) -> str:
    """توقيع رد الخادم بنفس خوارزمية HMAC-SHA256 المستخدمة في الطلبات."""
    text = response_canonical_string(
        method, path, timestamp, nonce, sequence, body_digest(body), request_nonce
    )
    return hmac.new(str(key).encode("utf-8"), text.encode("utf-8"), hashlib.sha256).hexdigest()


@dataclass(frozen=True)
class ProtocolClientConfig:
    """إعدادات جلسة العميل — ساعة ومولد نونس قابلان للحقن للاختبار الحتمي."""

    device_id: str
    timestamp_window: float = TIMESTAMP_WINDOW
    clock: Callable[[], float] = time.time
    nonce_factory: Callable[[], str] = lambda: secrets.token_hex(16)

    def __post_init__(self) -> None:
        if not str(self.device_id or "").strip():
            raise AndroidProtocolError("معرف الجهاز مطلوب لبناء جلسة البروتوكول.")
        if float(self.timestamp_window) <= 0:
            raise AndroidProtocolError("نافذة الطابع الزمني يجب أن تكون موجبة.")


class SequenceTracker:
    """مخصص تسلسل رتيب للطلبات الصادرة — مع إعادة مزامنة لا ترجع للخلف."""

    def __init__(self, start: int = 0, store: MutableMapping | None = None,
                 key: str = "request") -> None:
        self._store: MutableMapping = {} if store is None else store
        self._key = str(key or "request")
        if self._key not in self._store:
            self._store[self._key] = int(start)

    def next(self) -> int:
        value = int(self._store.get(self._key, 0)) + 1
        self._store[self._key] = value
        return value

    @property
    def last(self) -> int:
        return int(self._store.get(self._key, 0))

    def resync(self, last_accepted) -> None:
        """إعادة مزامنة بعد فقد التزامن مع الخادم؛ القيم الأقل تُتجاهل دائمًا."""
        try:
            accepted = int(last_accepted)
        except (TypeError, ValueError):
            raise AndroidProtocolError("قيمة إعادة المزامنة يجب أن تكون رقمًا صحيحًا.") from None
        current = int(self._store.get(self._key, 0))
        self._store[self._key] = max(current, accepted)


class AndroidRequestSigner:
    """موقِّع طلبات العميل — نفس ترويسات ونص loky_link_security تمامًا."""

    def __init__(self, *, key_id: str, key: str, config: ProtocolClientConfig,
                 tracker: SequenceTracker | None = None) -> None:
        if not str(key_id or "").strip() or not str(key or "").strip():
            raise AndroidProtocolError("معرف ومفتاح التوقيع مطلوبان لبناء الموقِّع.")
        self.key_id = str(key_id)
        self._key = str(key)
        self.config = config
        self.tracker = tracker if tracker is not None else SequenceTracker()
        self._prev_key = ""
        self._prev_key_id = ""

    def signed_headers(self, *, method: str, path: str, body: bytes = b"",
                       now: float | None = None) -> dict:
        """الترويسات الخمس الموقَّعة جاهزة للإرسال — متوافقة سلكيًا مع الخادم."""
        method = str(method).upper()
        if not str(path or "").startswith("/"):
            raise AndroidProtocolError("مسار الطلب يجب أن يبدأ بـ /.")
        payload = bytes(body or b"")
        if len(payload) > MAX_PROTOCOL_BODY_BYTES:
            raise AndroidProtocolError("حجم جسم الطلب يتجاوز حد البروتوكول.")
        moment = self.config.clock() if now is None else float(now)
        ts = str(round(moment, 3))
        nonce = str(self.config.nonce_factory() or "").strip()
        if not nonce or len(nonce) > MAX_NONCE_CHARS:
            raise AndroidProtocolError("مولد النونس أرجع قيمة فارغة أو طويلة جدًا.")
        sequence = self.tracker.next()
        signature = sign_request(self._key, method, path, ts, nonce, str(sequence), payload)
        return {
            SIGN_KEY_HEADER: self.key_id,
            SIGN_TS_HEADER: ts,
            SIGN_NONCE_HEADER: nonce,
            SIGN_SEQ_HEADER: str(sequence),
            SIGN_HEADER: signature,
        }

    def rotate_key(self, *, new_key_id: str, new_key: str) -> None:
        """تدوير من جهة المالك: توقيع فوري بالمفتاح الجديد وحفظ السابق للمطابقة."""
        if not str(new_key_id or "").strip() or not str(new_key or "").strip():
            raise AndroidProtocolError("التدوير يحتاج معرفًا ومفتاحًا جديدين غير فارغين.")
        self._prev_key, self._prev_key_id = self._key, self.key_id
        self.key_id = str(new_key_id)
        self._key = str(new_key)

    @property
    def previous_key_id(self) -> str:
        return self._prev_key_id


@dataclass(frozen=True)
class ProtocolRequest:
    """طلب جاهز للإرسال: الترويسات الخمس + الجسم + بيانات وصفية للتتبع."""

    method: str
    path: str
    body: bytes
    headers: Mapping
    meta: Mapping


@dataclass(frozen=True)
class ProtocolVerdict:
    """نتيجة تحقق الرد: ok + سبب عربي عند الرفض + الرد الأصلي."""

    ok: bool
    reason_ar: str = ""
    response: Any = None


class AndroidProtocolSession:
    """جلسة عميل نقية: طلب موقَّع + تحقق رد موقَّع + حماية إعادة على الاتجاهين."""

    def __init__(self, *, device_id: str, key_id: str, key: str,
                 server_device_id: str = DEFAULT_SERVER_DEVICE_ID,
                 response_key: str = "", response_key_id: str = "",
                 config: ProtocolClientConfig | None = None,
                 sequence_store: MutableMapping | None = None) -> None:
        self.config = config if config is not None else ProtocolClientConfig(device_id=device_id)
        self.server_device_id = str(server_device_id or DEFAULT_SERVER_DEVICE_ID)
        self.signer = AndroidRequestSigner(
            key_id=key_id,
            key=key,
            config=self.config,
            tracker=SequenceTracker(store=sequence_store, key="request"),
        )
        self._response_key = str(response_key or key)
        self._response_key_id = str(response_key_id or key_id)
        self._response_replay = ReplayGuard()

    def build_request(self, *, method: str, path: str, body: bytes = b"") -> ProtocolRequest:
        """يبني طلبًا موقَّعًا كاملًا مع بيانات وصفية تربط الرد به لاحقًا."""
        method = str(method).upper()
        headers = self.signer.signed_headers(
            method=method, path=str(path), body=bytes(body or b"")
        )
        meta = {
            "device_id": self.config.device_id,
            "key_id": headers[SIGN_KEY_HEADER],
            "timestamp": headers[SIGN_TS_HEADER],
            "nonce": headers[SIGN_NONCE_HEADER],
            "sequence": int(headers[SIGN_SEQ_HEADER]),
        }
        return ProtocolRequest(
            method=method,
            path=str(path),
            body=bytes(body or b""),
            headers=headers,
            meta=meta,
        )

    def verify_response(self, response, *, request: ProtocolRequest,
                        body: bytes = b"", now: float | None = None) -> ProtocolVerdict:
        """التحقق الكامل للرد قبل قبول محتواه: بنية، ربط بالطلب، طابع، توقيع، ثم إعادة.

        ترتيب الفحوص مقصود: سجل الإعادة (النونس والتسلسل) لا يُستهلك إلا بعد
        إثبات التوقيع، تمامًا كما يفعل الخادم في الاتجاه المعاكس.
        """
        if not isinstance(response, Mapping):
            return ProtocolVerdict(False, "الرد ليس كائن بيانات صالحًا.")
        required = (
            RESPONSE_KEY_ID_FIELD, RESPONSE_TS_FIELD, RESPONSE_NONCE_FIELD,
            RESPONSE_SEQ_FIELD, RESPONSE_SIGNATURE_FIELD, RESPONSE_REQUEST_NONCE_FIELD,
        )
        missing = [
            name for name in required if not str(response.get(name) or "").strip()
        ]
        if missing:
            return ProtocolVerdict(False, "الرد الموقَّع ناقص الحقول: " + ", ".join(missing) + ".")
        request_nonce = str(request.meta.get("nonce", ""))
        if str(response.get(RESPONSE_REQUEST_NONCE_FIELD)) != request_nonce:
            return ProtocolVerdict(False, "نونس الطلب في الرد لا يطابق الطلب الأصلي؛ يُرفض.")
        payload = bytes(body or b"")
        if len(payload) > MAX_PROTOCOL_BODY_BYTES:
            return ProtocolVerdict(False, "جسم الرد يتجاوز حد البروتوكول.")
        moment = self.config.clock() if now is None else float(now)
        try:
            ts = float(str(response.get(RESPONSE_TS_FIELD)))
            seq = int(str(response.get(RESPONSE_SEQ_FIELD)))
        except ValueError:
            return ProtocolVerdict(False, "طابع زمني أو رقم تسلسل للرد غير صالح.")
        if abs(moment - ts) > float(self.config.timestamp_window):
            return ProtocolVerdict(False, "الرد خارج النافذة الزمنية؛ تحقق من ساعة الجهاز.")
        nonce = str(response.get(RESPONSE_NONCE_FIELD))
        expected = sign_response(
            self._response_key,
            method=request.method,
            path=request.path,
            timestamp=str(response.get(RESPONSE_TS_FIELD)),
            nonce=nonce,
            sequence=str(response.get(RESPONSE_SEQ_FIELD)),
            body=payload,
            request_nonce=request_nonce,
        )
        if not hmac.compare_digest(expected, str(response.get(RESPONSE_SIGNATURE_FIELD))):
            return ProtocolVerdict(False, "توقيع الرد غير صالح.")
        if not self._response_replay.check_sequence(self.server_device_id, seq):
            return ProtocolVerdict(False, "رقم تسلسل الرد مكرر أو رجوعي؛ يُرفض كإعادة إرسال.")
        if not self._response_replay.check_nonce(self.server_device_id, nonce, moment):
            return ProtocolVerdict(False, "نونس الرد مستخدم من قبل؛ يُرفض كإعادة إرسال.")
        return ProtocolVerdict(True, "", response)

    def rotate_signing_key(self, *, new_key_id: str, new_key: str) -> None:
        """تدوير مفتاح الطلبات الصادرة (نفس دلالات تدوير الخادم)."""
        self.signer.rotate_key(new_key_id=new_key_id, new_key=new_key)

    def resync_sequence(self, last_accepted) -> None:
        """إعادة مزامنة التسلسل الصادر بعد فقد التزامن — بلا رجوع للخلف."""
        self.signer.tracker.resync(last_accepted)


def build_server_response(*, key: str, key_id: str, method: str, path: str,
                          request_nonce: str, body: bytes = b"", status: int = 200,
                          sequence: int = 1, nonce: str = "", now: float | None = None,
                          clock: Callable[[], float] = time.time,
                          nonce_factory: Callable[[], str] = lambda: secrets.token_hex(16)) -> dict:
    """يبني مغلف رد موقَّعًا من جهة الخادم (الكمبيوتر) — يُتحقق منه بـ AndroidProtocolSession."""
    payload = bytes(body or b"")
    if len(payload) > MAX_PROTOCOL_BODY_BYTES:
        raise AndroidProtocolError("جسم الرد يتجاوز حد البروتوكول.")
    moment = clock() if now is None else float(now)
    ts = str(round(moment, 3))
    nonce_value = str(nonce or nonce_factory() or "").strip()
    if not nonce_value or len(nonce_value) > MAX_NONCE_CHARS:
        raise AndroidProtocolError("نونس الرد فارغ أو طويل جدًا.")
    signature = sign_response(
        key,
        method=method,
        path=path,
        timestamp=ts,
        nonce=nonce_value,
        sequence=str(int(sequence)),
        body=payload,
        request_nonce=str(request_nonce),
    )
    return {
        RESPONSE_KEY_ID_FIELD: str(key_id),
        RESPONSE_TS_FIELD: ts,
        RESPONSE_NONCE_FIELD: nonce_value,
        RESPONSE_SEQ_FIELD: str(int(sequence)),
        RESPONSE_SIGNATURE_FIELD: signature,
        RESPONSE_REQUEST_NONCE_FIELD: str(request_nonce),
        RESPONSE_BODY_SHA_FIELD: body_digest(payload),
        RESPONSE_STATUS_FIELD: int(status),
    }
