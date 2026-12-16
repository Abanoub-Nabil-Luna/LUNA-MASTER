# -*- coding: utf-8 -*-
"""توقيع طلبات ربط الموبايل وحمايتها من الإعادة + خريطة الصلاحيات المقسّمة.

هذه الطبقة تخدم نظام #6 (security_governance) في كتالوج الـ 60 نظامًا:
- مفتاح توقيع HMAC-SHA256 لكل جهاز يُصدَر عند الاقتران، يُخزَّن في سجل الأجهزة
  عند الكمبيوتر (نفس مكان بيانات الاقتران) ويُسلَّم للتطبيق مرة واحدة فقط.
- الطلب الموقَّع يحمل خمسة ترويسات: معرّف المفتاح، الطابع الزمني (ثوانٍ)، نونس
  عشوائي لمرة واحدة، رقم تسلسل رتيب التصاعد، والتوقيع السداسي على النص القانوني
  المكوَّن من ستة أسطر مفصولة بسطر جديد:
  METHOD \n PATH \n TIMESTAMP \n NONCE \n SEQUENCE \n SHA256(BODY)
- الحماية من الإعادة ثلاث طبقات مستقلة: نافذة زمنية ±120 ثانية، سجل نونس لكل
  جهاز بعمر 300 ثانية وسقف ذاكرة 4096، ورقم تسلسل يجب أن يتجاوز آخر رقم مقبول.
  فحص التسلسل/النونس يقع بعد نجاح التوقيع فقط حتى لا يستهلك طلب مزيَّف حالة
  الجهاز الحقيقية (منع حجب بحقن أرقام تسلسل).
- تدوير المفتاح من جهة المالك: مفتاح جديد فورًا، والمفتاح السابق يبقى مقبولًا
  في مهلة PREV_KEY_GRACE ثم يُرفض نهائيًا.
- خريطة أوامر الكمبيوتر إلى نطاقات مقسّمة (pc:files / pc:input / pc:power /
  pc:screen)؛ النطاق الرئيسي pc:control يمنح الكل توافقًا مع الأجهزة القديمة،
  وأوامر المراقبة القرائية (status/processes) تبقى على النطاق الرئيسي.
- الأجهزة المربوطة قبل هذه الطبقة (بلا مفتاح) تستمر بالمصادقة الحالية؛ وأي
  جهاز يملك مفتاحًا يصبح التوقيع عليه إلزاميًا (fail-closed).

ملاحظة موثَّقة: نص التوقيع يغطي المسار بدون query — قيم query (مثل limit في
/v1/history) غير موقَّعة، والمصادقة والصلاحيات تبقى مطلوبة دائمًا على كل المسارات.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
import time

SIGNING_VERSION = 1
TIMESTAMP_WINDOW = 120.0        # نافذة الطابع الزمني المقبولة (ثانية)
NONCE_TTL = 300.0               # عمر النونس في السجل (أطول من النافذة الزمنية)
NONCE_CACHE_MAX = 4096          # سقف النونس المخزَّن لكل جهاز
PREV_KEY_GRACE = 600.0          # مهلة المفتاح السابق بعد التدوير (ثانية)

SIGN_KEY_HEADER = "X-VEIO-Key-Id"
SIGN_TS_HEADER = "X-VEIO-Timestamp"
SIGN_NONCE_HEADER = "X-VEIO-Nonce"
SIGN_SEQ_HEADER = "X-VEIO-Sequence"
SIGN_HEADER = "X-VEIO-Signature"

PC_SCOPES = ("pc:files", "pc:input", "pc:power", "pc:screen")

# أسماء عربية لأوامر المالك (بعد تطبيع _norm في loky_link)
ARABIC_SCOPE_NAMES = {
    "التحكم": "pc:control", "تحكم": "pc:control",
    "الملفات": "pc:files", "ملفات": "pc:files",
    "الكتابه": "pc:input", "كتابه": "pc:input",
    "الادخال": "pc:input", "ادخال": "pc:input",
    "الطاقه": "pc:power", "طاقه": "pc:power",
    "الشاشه": "pc:screen", "شاشه": "pc:screen",
}

_FILES_ACTIONS = frozenset({"list_dir", "search_files", "put_file", "get_file"})
_INPUT_ACTIONS = frozenset({
    "mouse_move", "mouse_abs", "mouse_click", "scroll", "type_text", "key_combo",
    "clip_get", "clip_set",
    "macro_list", "macro_run", "macro_save", "macro_delete",
    "open_app", "open_url",
    "volume_up", "volume_down", "mute", "play_pause", "next", "prev",
})
_POWER_ACTIONS = frozenset({"sleep", "shutdown", "restart", "cancel_power", "kill_process"})
_SCREEN_ACTIONS = frozenset({"screenshot", "lock"})

_PC_ACTION_SCOPES: dict[str, str] = {}
for _action in _FILES_ACTIONS:
    _PC_ACTION_SCOPES[_action] = "pc:files"
for _action in _INPUT_ACTIONS:
    _PC_ACTION_SCOPES[_action] = "pc:input"
for _action in _POWER_ACTIONS:
    _PC_ACTION_SCOPES[_action] = "pc:power"
for _action in _SCREEN_ACTIONS:
    _PC_ACTION_SCOPES[_action] = "pc:screen"


def required_pc_scope(action: str) -> str | None:
    """النطاق الفرعي المطلوب لأمر الكمبيوتر؛ None لأوامر المراقبة القرائية."""
    return _PC_ACTION_SCOPES.get(str(action or "").strip())


def scope_categories(scopes) -> dict[str, bool]:
    """قدرات الجهاز لكل فئة صلاحيات (النطاق الرئيسي pc:control يمنح الكل)."""
    owned = set(scopes or ())
    master = "pc:control" in owned
    return {name: master or name in owned for name in PC_SCOPES}


def canonical_string(method: str, path: str, timestamp: str, nonce: str,
                     sequence: str, body_sha256: str) -> str:
    """النص القانوني الموحَّد الذي يُوقَّع بـ HMAC-SHA256."""
    return "\n".join([
        str(method).upper(), str(path), str(timestamp), str(nonce),
        str(sequence), str(body_sha256),
    ])


def body_digest(body: bytes) -> str:
    return hashlib.sha256(bytes(body or b"")).hexdigest()


def sign_request(key: str, method: str, path: str, timestamp: str, nonce: str,
                 sequence: str, body: bytes) -> str:
    """توقيع الطلب بنفس خوارزمية التحقق (للاختبارات وتوثيق العميل)."""
    text = canonical_string(method, path, timestamp, nonce, sequence, body_digest(body))
    return hmac.new(str(key).encode("utf-8"), text.encode("utf-8"), hashlib.sha256).hexdigest()


def _float_or(value, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


class ReplayGuard:
    """سجل نونس + أرقام تسلسل لكل جهاز ضد إعادة إرسال الطلبات."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._nonces: dict[str, list[tuple[str, float]]] = {}
        self._sequence: dict[str, int] = {}

    @staticmethod
    def _purge(rows: list[tuple[str, float]], now: float) -> list[tuple[str, float]]:
        keep = [row for row in rows if now - row[1] <= NONCE_TTL]
        if len(keep) > NONCE_CACHE_MAX:
            keep = keep[-NONCE_CACHE_MAX:]
        return keep

    def check_nonce(self, device_id: str, nonce: str, now: float) -> bool:
        """True لو النونس جديد؛ يسجّله وينظّف المنتهي (التنظيف بمرور now نفسه)."""
        with self._lock:
            rows = self._purge(self._nonces.get(device_id, []), now)
            fresh = all(n != nonce for n, _ in rows)
            if fresh:
                rows.append((str(nonce), now))
            self._nonces[device_id] = rows
            return fresh

    def check_sequence(self, device_id: str, seq: int) -> bool:
        """True لو الرقم تجاوز آخر رقم مقبول لهذا الجهاز (تصاعد رتيب)."""
        with self._lock:
            last = self._sequence.get(device_id)
            if last is not None and seq <= last:
                return False
            self._sequence[device_id] = int(seq)
            return True

    def reset(self, device_id: str) -> None:
        with self._lock:
            self._sequence.pop(device_id, None)
            self._nonces.pop(device_id, None)


class LinkSecurity:
    """إصدار/تدوير مفاتيح التوقيع والتحقق الشامل من الطلب الموقَّع."""

    def __init__(self, *, timestamp_window: float = TIMESTAMP_WINDOW,
                 prev_key_grace: float = PREV_KEY_GRACE, clock=time.time) -> None:
        self.TIMESTAMP_WINDOW = float(timestamp_window)
        self.PREV_KEY_GRACE = float(prev_key_grace)
        self._clock = clock
        self.guard = ReplayGuard()

    def issue_key(self) -> tuple[str, str]:
        """(key_id, key) جديدان — المفتاح يُخزَّن عند الخادم ويُسلَّم للتطبيق مرة."""
        return "k" + secrets.token_hex(6), secrets.token_urlsafe(32)

    def reset_sequence(self, device_id: str) -> None:
        self.guard.reset(str(device_id or ""))

    def verify_request(self, device: dict, *, method: str, path: str, headers,
                       body: bytes, now: float) -> tuple[bool, str | None]:
        """(ok, سبب الرفض بالعربية) — جهاز بلا مفتاح توقيع يُقبل دائمًا هنا."""
        key = str(device.get("signing_key") or "")
        if not key:
            return True, None  # جهاز قديم قبل طبقة التوقيع: المصادقة الحالية تكفي
        device_id = str(device.get("id", ""))
        got = {name: str(headers.get(name) or "") for name in
               (SIGN_KEY_HEADER, SIGN_TS_HEADER, SIGN_NONCE_HEADER,
                SIGN_SEQ_HEADER, SIGN_HEADER)}
        if not all(got.values()):
            return False, "توقيع الطلب ناقص: الترويسات الخمس الموقَّعة مطلوبة."
        if got[SIGN_KEY_HEADER] != str(device.get("signing_key_id") or ""):
            # مفتاح سابق خلال مهلة التدوير مقبول، وبعدها يُرفض نهائيًا.
            prev_id = str(device.get("signing_prev_key_id") or "")
            prev_key = str(device.get("signing_prev_key") or "")
            prev_until = _float_or(device.get("signing_prev_until"), 0.0)
            if not (prev_key and prev_id and got[SIGN_KEY_HEADER] == prev_id
                    and now <= prev_until):
                return False, "معرّف مفتاح التوقيع غير مطابق."
            key = prev_key
        try:
            ts = float(got[SIGN_TS_HEADER])
            seq = int(got[SIGN_SEQ_HEADER])
        except ValueError:
            return False, "الطابع الزمني أو رقم التسلسل غير صالح."
        if abs(now - ts) > self.TIMESTAMP_WINDOW:
            return False, "الطلب خارج النافذة الزمنية؛ تحقق من ساعة الجهاز."
        expected = sign_request(key, method, path, got[SIGN_TS_HEADER],
                                got[SIGN_NONCE_HEADER], got[SIGN_SEQ_HEADER], body)
        if not hmac.compare_digest(expected, got[SIGN_HEADER]):
            return False, "توقيع الطلب غير صالح."
        # بعد إثبات التوقيع فقط: تسجيل حالة الإعادة (النونس والتسلسل).
        if not self.guard.check_sequence(device_id, seq):
            return False, "رقم التسلسل مكرر أو رجوعي؛ يُرفض كإعادة إرسال."
        if not self.guard.check_nonce(device_id, got[SIGN_NONCE_HEADER], now):
            return False, "الطلب مكرر (نونس مستخدم من قبل)؛ يُرفض كإعادة إرسال."
        return True, None
