"""VEIO mobile companion API (chat, shared memory and guarded PC controls).

The server binds to loopback by default. A phone-accessible listener requires
TLS, or an explicit development-only opt-in for private RFC1918 LAN traffic.
Pairing codes are single-use and short-lived; device credentials are stored as
SHA-256 hashes. All PC actions remain behind VEIO's existing approval gate.

Request signing (security_governance): newly paired devices receive an HMAC-SHA256
signing key and MUST sign every request (timestamp window + single-use nonce +
monotonic per-device sequence + body digest); missing, invalid or replayed
signatures are rejected fail-closed. Keys rotate by owner command and the
previous key stays valid for a short grace window. PC permissions are split
into pc:files / pc:input / pc:power / pc:screen scopes next to the master
pc:control scope.
"""

from __future__ import annotations

import hashlib
import inspect
import hmac
import ipaddress
import json
import os
import re
import secrets
import socket
import subprocess
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DEFAULT_PORT = 8765
PAIR_TTL = 120

# Device permissions are granted by the desktop owner, never requested by the
# phone client itself. PC control is deliberately excluded from pair defaults,
# and so is study sync: it moves personal study data between the owner's own
# devices only after an explicit per-device grant.
DEFAULT_DEVICE_SCOPES = frozenset({"chat", "history", "memory:read", "memory:write"})
# صلاحيات الكمبيوتر المقسّمة (security_governance): النطاق الرئيسي pc:control
# يمنح كل الفئات (توافقًا مع الأجهزة القديمة)، وكل فئة تُمنح منفصلة لكل جهاز.
PC_DEVICE_SCOPES = frozenset({"pc:files", "pc:input", "pc:power", "pc:screen"})
VALID_DEVICE_SCOPES = DEFAULT_DEVICE_SCOPES | {"pc:control", "study:sync", "voice:send", "notifications:read", "attachments:send"} | PC_DEVICE_SCOPES
MAX_BODY = 64 * 1024
MAX_BODY_PC = 12 * 1024 * 1024          # رفع ملف للكمبيوتر (حد الملف 8 ميجا بعد base64)
MAX_BODY_IMAGES = 12 * 1024 * 1024      # شات بصور (الموبايل بيصغّرها قبل الإرسال)
MAX_BODY_SYNC = 24 * 1024 * 1024        # حمولة مزامنة الدراسة (بطاقات/خطط/ملاحظات/جلسات)
MAX_IMAGES = 4
MAX_IMAGE_B64 = 4 * 1024 * 1024
MAX_PDF_B64 = 9 * 1024 * 1024          # ملف PDF (الموبايل بيحدّه بـ 7 ميجا قبل base64)
MAX_PROFILE = 1500
_IMAGE_MIMES = {"image/jpeg", "image/png", "image/webp", "application/pdf"}
_B64_RE = re.compile(r"^[A-Za-z0-9+/=\s]+$")
_VOICE_MIMES = {"audio/ogg", "audio/mp4", "audio/mpeg", "audio/webm"}
MAX_BODY_VOICE = 6 * 1024 * 1024          # رسالة صوتية من الموبايل (حد base64 4 ميجا)
MAX_VOICE_B64 = 4 * 1024 * 1024
MAX_VOICE_MS = 10 * 60 * 1000             # أقصى مدة رسالة صوتية (10 دقائق)
MAX_BODY_ATTACHMENTS = 20 * 1024 * 1024   # دفعة مرفقات شات (أربع × 4MB base64 كحد أقصى)

_TAILSCALE = ipaddress.ip_network("100.64.0.0/10")   # شبكة Tailscale (للوصول من برّه البيت)
MAX_TEXT = 4000
MAX_HISTORY = 200
_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # من غير O/0/I/1 عشان القراءة


def _norm(text: str) -> str:
    t = re.sub(r"[ً-ٟـ]", "", str(text or "")).strip()
    return t.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه"}))


def is_local_client(ip: str, own_ip: str | None = None) -> bool:
    """مسموح: عناوين الشبكات الخاصة/المحلية، أو أي جهاز على نفس /24 بتاع الكمبيوتر نفسه
    (بعض الراوترات بتستخدم نطاق «عام» كشبكة داخلية زي 193.168.1.x)."""
    try:
        addr = ipaddress.ip_address(ip.split("%")[0])
    except ValueError:
        return False
    if getattr(addr, "ipv4_mapped", None):
        addr = addr.ipv4_mapped
    if addr.is_private or addr.is_loopback or addr.is_link_local:
        return True
    if addr.version == 4 and addr in _TAILSCALE:
        return True
    if own_ip and addr.version == 4:
        try:
            return addr in ipaddress.ip_network(f"{own_ip}/24", strict=False)
        except ValueError:
            return False
    return False


def local_ip() -> str:
    """عنوان الجهاز على الشبكة المحلية (من غير ما يتبعت أي حزمة فعلية)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def tailscale_ip() -> str | None:
    """عنوان Tailscale بتاع الكمبيوتر (100.64/10) لو متثبّت، عشان الموبايل يوصله من أي مكان. None لو مفيش."""
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ipaddress.ip_address(ip) in _TAILSCALE:
                return ip
    except (OSError, ValueError):
        pass
    try:
        out = subprocess.run(["tailscale", "ip", "-4"], capture_output=True, text=True, timeout=3).stdout.split()
        for ip in out:
            if ipaddress.ip_address(ip) in _TAILSCALE:
                return ip
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return None


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


try:
    from .veio_link_transport import build_server_tls_context, client_allowed_for_transport, resolve_link_transport
except ImportError:  # direct-module import used by the application bootstrap
    from veio_link_transport import build_server_tls_context, client_allowed_for_transport, resolve_link_transport

try:
    from .loky_link_security import (
        LinkSecurity, ARABIC_SCOPE_NAMES, required_pc_scope, scope_categories,
    )
    from .loky_link_storage import LinkAttachmentStore
    from .loky_link_uploads import LinkUploadStore
    from .loky_companion_notifications import CompanionNotificationStore
except ImportError:  # direct-module import used by the application bootstrap
    from loky_link_security import (
        LinkSecurity, ARABIC_SCOPE_NAMES, required_pc_scope, scope_categories,
    )
    from loky_link_storage import LinkAttachmentStore
    from loky_link_uploads import LinkUploadStore
    from loky_companion_notifications import CompanionNotificationStore


class RequestSignatureError(Exception):
    """توقيع طلب الربط مفقود أو غير صالح — يُرفض دائمًا (fail-closed)."""

from lok_brand import brandify  # noqa: E402
from loky_pc_remote import (PcRemote, mac_addresses, INPUT_ACTIONS,
                            DANGEROUS_ACTIONS)  # noqa: E402

_PC_LOCK_ACTIONS = (INPUT_ACTIONS | DANGEROUS_ACTIONS | {
    'lock', 'volume_up', 'volume_down', 'mute', 'play_pause', 'next', 'prev',
    'open_app', 'open_url', 'cancel_power', 'put_file', 'kill_process', 'clip_set',
    'macro_run', 'macro_save', 'macro_delete',
})
_PC_LOCK_TTL_SECONDS = 300.0


class LinkManager:
    def __init__(
        self,
        base_dir,
        handlers: dict,
        port: int = DEFAULT_PORT,
        host: str | None = None,
        *,
        tls_certfile: str | None = None,
        tls_keyfile: str | None = None,
        allow_insecure_lan: bool | None = None,
        control_lock=None,
        control_lock_timeout: float = 30.0,
    ):
        self.dir = Path(base_dir) / "lok_data"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.h = handlers
        self._host_explicit = host is not None or bool(os.environ.get("VEIO_LINK_HOST"))
        transport = resolve_link_transport(
            host=host,
            tls_certfile=tls_certfile,
            tls_keyfile=tls_keyfile,
            allow_insecure_lan=allow_insecure_lan,
        )
        self.port, self.host = int(port), transport.host
        self.scheme = transport.scheme
        self.tls_certfile, self.tls_keyfile = transport.tls_certfile, transport.tls_keyfile
        self.allow_insecure_lan = transport.allow_insecure_lan
        self.public_host = str(os.environ.get("VEIO_LINK_PUBLIC_HOST", "")).strip()
        self.settings_file = self.dir / "link_settings.json"
        self.devices_file = self.dir / "link_devices.json"
        self.chat_file = self.dir / "mobile_chat.json"
        self._lock = threading.RLock()
        self._chat_slots = threading.Semaphore(2)
        self._server = None
        self._thread = None
        self._pair = None            # {"code","expires"}
        self._fails, self._locked_until = 0, 0.0
        self.security = LinkSecurity()   # توقيع الطلبات + الحماية من الإعادة
        # نظام #21: مخزن مرفقات/صوت آمن المسار (بلا شبكة) + معالج افتراضي للرسائل
        # الصوتية يُسجَّل فقط إن لم يمرّر التطبيق معالجه الخاص؛ المسار يبقى
        # مقفولًا بنطاق voice:send وfail-closed كالسابق.
        self.attachments = LinkAttachmentStore(Path(str(getattr(self, "dir", ""))) / "attachments")
        if "voice_note" not in handlers:
            self.h = dict(self.h)
            self.h["voice_note"] = self._default_voice_note_save
        # نظام #21: مخزن مرفقات عام (صور/ملفات) — معالج افتراضي "attachments_save"
        # يُسجَّل فقط إن لم يمرر التطبيق معالجه الخاص.
        self.uploads = LinkUploadStore(Path(str(getattr(self, "dir", ""))) / "uploads")
        if "attachments_save" not in self.h:
            self.h = dict(self.h)
            self.h["attachments_save"] = self._default_attachments_save
        # نظام #21: سجل إشعارات الرفيق الافتراضي لمسار /v1/notifications —
        # يُسجَّل فقط إن لم يمرر التطبيق معالجه الخاص (الاشتراك يبقى للمالك).
        self.notifications_store = CompanionNotificationStore(Path(str(getattr(self, "dir", ""))) / "notifications")
        if "notifications_recent" not in self.h:
            self.h = dict(self.h)
            self.h["notifications_recent"] = self._default_notifications_recent
        self.settings = {"enabled": False, "pc_control": False}
        self._pc = None
        self._control_lock = control_lock
        self._control_lock_timeout = max(0.1, float(control_lock_timeout))
        self.settings.update(self._read(self.settings_file, {}) or {})
        if self.port == DEFAULT_PORT and self.settings.get("port"):
            self.port = int(self.settings["port"])

    # ---------- تخزين ----------
    @staticmethod
    def _read(path: Path, default):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, type(default)) else default
        except (OSError, ValueError):
            return default

    @staticmethod
    def _write(path: Path, data):
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)

    def _devices(self) -> list:
        return self._read(self.devices_file, {"devices": []}).get("devices", [])

    def _save_devices(self, devices):
        self._write(self.devices_file, {"devices": devices})

    def devices(self) -> list[dict]:
        """الأجهزة المربوطة بدون أي توكن/بصمة، مع نطاقات الصلاحيات."""
        return [
            {
                **{k: d[k] for k in ("id", "name", "created", "last_seen") if k in d},
                "scopes": sorted(self._device_scopes(d)),
                "signing": bool(d.get("signing_key")),
            }
            for d in self._devices()
        ]

    @staticmethod
    def _device_scopes(device: dict) -> set[str]:
        raw = device.get("scopes")
        if not isinstance(raw, list):
            # One-time migration for already-paired phones. Legacy access to
            # chat/history/memory is retained, but PC control is never inherited.
            return set(DEFAULT_DEVICE_SCOPES)
        return {str(value) for value in raw if str(value) in VALID_DEVICE_SCOPES}

    @staticmethod
    def _require_device_scope(device: dict, scope: str) -> None:
        if scope not in LinkManager._device_scopes(device):
            raise PermissionError(f"هذا الجهاز لا يمتلك صلاحية: {scope}")

    def set_device_scope(self, name_or_id: str, scope: str, enabled: bool = True) -> dict:
        """Owner-side grant/revoke; a phone cannot call this API for itself."""
        target = str(name_or_id or "").strip()
        permission = str(scope or "").strip()
        if not target:
            raise ValueError("حدد اسم الجهاز أو معرّفه.")
        if permission not in VALID_DEVICE_SCOPES:
            raise ValueError("الصلاحية غير معروفة.")
        with self._lock:
            devices = self._devices()
            normalized_target = _norm(target)
            matches = [
                d for d in devices
                if target == str(d.get("id", "")) or normalized_target == _norm(d.get("name", ""))
            ]
            if not matches:
                raise ValueError("لم أجد الجهاز المطلوب.")
            if len(matches) > 1:
                raise ValueError("اسم الجهاز مكرر؛ استخدم معرّف الجهاز بدل الاسم.")
            device = matches[0]
            scopes = self._device_scopes(device)
            if enabled:
                scopes.add(permission)
            else:
                scopes.discard(permission)
            device["scopes"] = sorted(scopes)
            self._save_devices(devices)
            return {"id": device["id"], "name": device["name"], "scopes": sorted(scopes)}

    def device_permissions(self, device: dict) -> dict:
        scopes = self._device_scopes(device)
        return {"device_id": str(device.get("id", "")), "scopes": sorted(scopes),
                "pc_categories": scope_categories(scopes),
                "signing_required": bool(device.get("signing_key"))}

    # ---------- تشغيل/إيقاف ----------
    @property
    def running(self) -> bool:
        return self._server is not None

    def start(self) -> int:
        with self._lock:
            if self._server:
                return self.port
            manager = self

            class Handler(_Handler):
                mgr = manager

            server = ThreadingHTTPServer((self.host, self.port), Handler)
            server.daemon_threads = True
            if self.scheme == "https":
                try:
                    context = build_server_tls_context(self.tls_certfile, self.tls_keyfile)
                    server.socket = context.wrap_socket(server.socket, server_side=True)
                except Exception:
                    server.server_close()
                    raise
            self._server = server
            self.port = self._server.server_address[1]
            self._thread = threading.Thread(target=self._server.serve_forever, daemon=True, name="veio-link")
            self._thread.start()
            self.settings.update(enabled=True, port=self.port)
            self._write(self.settings_file, self.settings)
            return self.port

    def stop(self, remember=True):
        with self._lock:
            server, self._server = self._server, None
            self._pair = None
        if server:
            server.shutdown()
            server.server_close()
        if remember:
            self.settings["enabled"] = False
            self._write(self.settings_file, self.settings)

    def autostart(self):
        """شغّل الخادم لو المستخدم كان مفعّله قبل كده."""
        if self.settings.get("enabled") and not self.running:
            try:
                self.start()
            except OSError:
                self.settings["enabled"] = False

    # ---------- الربط ----------
    def new_pairing(self) -> dict:
        if self.host in ("127.0.0.1", "::1", "localhost") and not self._host_explicit:
            raise RuntimeError(
                "ربط الهاتف الخارجي متوقف بأمان. اضبط VEIO_LINK_TLS_CERTFILE و"
                "VEIO_LINK_TLS_KEYFILE وشغّل VEIO_LINK_HOST=0.0.0.0، "
                "أو فعّل VEIO_LINK_ALLOW_INSECURE_LAN=1 للشبكة الخاصة الموثوقة فقط."
            )
        if self.scheme == "https" and not self.public_host:
            raise RuntimeError(
                "اضبط VEIO_LINK_PUBLIC_HOST على اسم أو عنوان موجود في SAN لشهادة TLS قبل إنشاء QR."
            )
        code = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(8))
        with self._lock:
            self._pair = {"code": code, "expires": time.time() + PAIR_TTL}
        advertised_host = self.public_host or (local_ip() if self.host in ("0.0.0.0", "::") else self.host)
        remote = tailscale_ip()
        payload = {
            "app": "veio", "legacy_app": "loky", "v": 1, "scheme": self.scheme,
            "host": advertised_host, "port": self.port, "code": code,
        }
        if remote:
            payload["remote"] = remote
        return {
            "code": f"{code[:4]}-{code[4:]}", "ttl": PAIR_TTL, "host": advertised_host,
            "port": self.port, "scheme": self.scheme, "remote": remote,
            "payload": json.dumps(payload, ensure_ascii=False),
        }

    def _pair_with(self, code: str, name: str):
        """(token, device) أو (None, سبب)."""
        now = time.time()
        with self._lock:
            if now < self._locked_until:
                return None, "locked"
            pair = self._pair
            code = re.sub(r"[^A-Za-z0-9]", "", str(code)).upper()
            ok = bool(pair) and now < pair["expires"] and hmac.compare_digest(pair["code"], code)
            if not ok:
                self._fails += 1
                if self._fails >= 5:
                    self._locked_until, self._fails = now + 60, 0
                return None, "bad_code"
            self._pair, self._fails = None, 0           # الكود لمرة واحدة
            token = secrets.token_urlsafe(32)
            signing_key_id, signing_key = self.security.issue_key()
            device = {"id": secrets.token_hex(4), "name": (str(name).strip() or "موبايل")[:40],
                      "token_hash": _hash(token), "created": datetime.now().isoformat(timespec="seconds"),
                      "last_seen": datetime.now().isoformat(timespec="seconds"),
                      "scopes": sorted(DEFAULT_DEVICE_SCOPES),
                      "signing_key": signing_key, "signing_key_id": signing_key_id,
                      "signing_prev_key": None, "signing_prev_key_id": None,
                      "signing_prev_until": 0.0}
            devices = self._devices()
            devices.append(device)
            self._save_devices(devices)
            return token, device

    def auth(self, token: str):
        if not token:
            return None
        digest = _hash(token)
        with self._lock:
            devices = self._devices()
            for d in devices:
                if hmac.compare_digest(d["token_hash"], digest):
                    d["last_seen"] = datetime.now().isoformat(timespec="seconds")
                    if not isinstance(d.get("scopes"), list):
                        d["scopes"] = sorted(DEFAULT_DEVICE_SCOPES)
                    self._save_devices(devices)
                    return d
        return None

    def revoke(self, name_or_id: str | None = None) -> int:
        with self._lock:
            devices = self._devices()
            keep = [] if name_or_id is None else [
                d for d in devices if name_or_id not in (d["id"], d["name"])]
            self._save_devices(keep)
            return len(devices) - len(keep)

    def rotate_signing_key(self, name_or_id: str) -> dict:
        """تدوير مفتاح توقيع جهاز: مفتاح جديد فورًا والقديم صالح في مهلة قصيرة.

        يبدأ من الكمبيوتر (المالك) فقط — الموبايل لا يقدر يدوّر مفتاحه بنفسه.
        المفتاح الجديد يُسلَّم نصًّا في رد الأمر ليُدخَل في تطبيق الموبايل مرة واحدة.
        """
        target = str(name_or_id or "").strip()
        if not target:
            raise ValueError("حدد اسم الجهاز أو معرّفه.")
        with self._lock:
            devices = self._devices()
            normalized_target = _norm(target)
            matches = [d for d in devices
                       if target == str(d.get("id", "")) or normalized_target == _norm(d.get("name", ""))]
            if not matches:
                raise ValueError("لم أجد الجهاز المطلوب.")
            device = matches[0]
            old_key, old_id = device.get("signing_key"), device.get("signing_key_id")
            new_id, new_key = self.security.issue_key()
            device["signing_key"], device["signing_key_id"] = new_key, new_id
            device["signing_prev_key"] = old_key
            device["signing_prev_key_id"] = old_id
            device["signing_prev_until"] = time.time() + self.security.PREV_KEY_GRACE
            self._save_devices(devices)
            self.security.reset_sequence(device.get("id", ""))
            return {"id": device["id"], "name": device["name"],
                    "signing_key": new_key, "signing_key_id": new_id,
                    "prev_key_id": old_id,
                    "prev_key_grace_seconds": self.security.PREV_KEY_GRACE}

    # ---------- شات الموبايل ----------
    def history(self, device_id: str, limit: int = 50) -> list[dict]:
        data = self._read(self.chat_file, {})
        return data.get(device_id, [])[-max(1, min(int(limit), MAX_HISTORY)):]

    def _append_history(self, device_id: str, role: str, content: str):
        with self._lock:
            data = self._read(self.chat_file, {})
            rows = data.setdefault(device_id, [])
            rows.append({"role": role, "content": content, "time": datetime.now().isoformat(timespec="seconds")})
            data[device_id] = rows[-MAX_HISTORY:]
            self._write(self.chat_file, data)

    @staticmethod
    def _clean_images(images) -> list[dict]:
        out = []
        for img in (images or [])[:MAX_IMAGES]:
            if not isinstance(img, dict):
                continue
            mime = str(img.get("mime") or "image/jpeg").lower()
            data = str(img.get("data") or "")
            if mime not in _IMAGE_MIMES:
                raise ValueError("نوع المرفق مش مدعوم (JPEG أو PNG أو WebP أو PDF بس).")
            limit = MAX_PDF_B64 if mime == "application/pdf" else MAX_IMAGE_B64
            if not data or len(data) > limit or not _B64_RE.match(data):
                raise ValueError("الصورة مش صالحة أو كبيرة قوي.")
            out.append({"mime": mime, "data": "".join(data.split())})
        return out

    @staticmethod
    def _clean_history(rows) -> list[dict] | None:
        if not isinstance(rows, list):
            return None
        out = []
        for r in rows[-20:]:
            if isinstance(r, dict) and r.get("role") in ("user", "assistant") and isinstance(r.get("content"), str):
                out.append({"role": r["role"], "content": r["content"][:MAX_TEXT]})
        return out

    def _call_chat_handler(self, text, history, mode, images, profile):
        fn = self.h["chat"]
        try:
            params = inspect.signature(fn).parameters
        except (TypeError, ValueError):
            params = {}
        extra = {}
        if "mode" in params:
            extra["mode"] = mode
        if "images" in params:
            extra["images"] = images
        if "profile" in params:
            extra["profile"] = profile
        return fn(text, history, **extra)

    def chat(self, device: dict, text: str, *, mode: str = "chat", images=None,
             history=None, profile: str = "") -> str:
        text = str(text or "").strip()[:MAX_TEXT]
        images = self._clean_images(images)
        if not text and not images:
            raise ValueError("الرسالة فاضية.")
        if not text:
            text = "حل/اشرح اللي في الصورة دي."
        mode = mode if mode in ("chat", "study") else "chat"
        profile = str(profile or "")[:MAX_PROFILE]
        remember = None if images else re.match(r"^(?:افتكر|احفظ)\s+(?:(?:ان|إن|أن)\s+)?(.+)$", text, re.S)
        if remember:
            self._require_device_scope(device, "memory:write")
            answer = self.h["add_fact"](remember.group(1).strip())
        else:
            if not self._chat_slots.acquire(timeout=1):
                raise RuntimeError("busy")
            try:
                hist = self._clean_history(history)
                if hist is None:
                    hist = self.history(device["id"], 20)
                answer = self._call_chat_handler(text, hist, mode, images, profile)
            finally:
                self._chat_slots.release()
        answer = brandify(answer)
        self._append_history(device["id"], "user", ("[صورة] " if images else "") + text)
        self._append_history(device["id"], "assistant", answer)
        return answer

    def _default_voice_note_save(self, payload, device_id=""):
        """نظام #21: المعالج الافتراضي للرسائل الصوتية عند غياب معالج التطبيق.
        يحفظ الصوت في مخزن المرفقات المحلي الآمن (بلا شبكة) ويعيد بياناته
        الوصفية، وكل رفض يرفع استثناء برسالة عربية تصل الهاتف. توقيع المعاملين
        مطابق لاستدعاء voice_note (payload=, device_id=)، ومعرف الجهاز الموثوق
        من المصادقة يعلو على أي قيمة يرسلها الهاتف في الحمولة.
        """
        data = dict(payload or {})
        data["device_id"] = str(device_id or data.get("device_id") or "")
        return self.attachments.save_voice_note(data)

    # ---------- التحكم في الكمبيوتر من الموبايل (مقفول افتراضيًا) ----------
    # ---------- الرسائل الصوتية من الموبايل (مقفولة افتراضيًا بنطاق صريح) ----------

    @staticmethod
    def _clean_voice(payload) -> dict:
        """تحقق حمولة الرسالة الصوتية: النوع، الحجم بعد base64، المدة."""
        if not isinstance(payload, dict):
            raise ValueError("الرسالة الصوتية غير صالحة.")
        mime = str(payload.get("mime") or "audio/ogg").lower()
        data = str(payload.get("data") or "")
        if mime not in _VOICE_MIMES:
            raise ValueError("صيغة الصوت غير مدعومة (OGG أو M4A أو MP3 أو WebM بس).")
        duration = payload.get("duration_ms")
        if not isinstance(duration, int) or isinstance(duration, bool) or duration < 0 or duration > MAX_VOICE_MS:
            duration = 0
        if not data or len(data) > MAX_VOICE_B64 or not _B64_RE.match(data):
            raise ValueError("الرسالة الصوتية مش صالحة أو كبيرة قوي.")
        return {"mime": mime, "data": "".join(data.split()), "duration_ms": duration}

    def _default_notifications_recent(self, limit=50):
        """نظام #21: المصدر الافتراضي لإشعارات الرفيق عند غياب معالج التطبيق —
        يقرأ من السجل المحلي فقط (بلا شبكة) ويعيد الأحدث أولًا."""
        return self.notifications_store.recent(limit)

    def attachments_upload(self, body: dict, device: dict) -> dict:
        """نظام #21: استقبال دفعة مرفقات (صور/ملفات) عبر المعالج المسجل —
        fail-closed عند غيابه، وحدود الجسم مفروضة في _body."""
        handler = self.h.get("attachments_save")
        if not callable(handler):
            raise RuntimeError("attachments unavailable")
        items = body.get("attachments")
        if not isinstance(items, list):
            raise ValueError("قائمة المرفقات مطلوبة.")
        return {"attachments": handler(items=items, device_id=str(device.get("id", "")))}

    def _default_attachments_save(self, items, device_id=""):
        """نظام #21: المصدر الافتراضي لحفظ مرفقات الرفيق — يمرر لمخزن الرفع
        المحلي بعد تحققه من النوع/الحجم/التوقيع السحري."""
        return self.uploads.save_batch(items, device_id=device_id)

    def voice_note(self, body: dict, device: dict) -> dict:
        """استقبال رسالة صوتية من جهاز مربوط — يحتاج نطاق voice:send من المالك
        ومعالجًا مسجلًا باسم voice_note في handlers، وإلا يفشل fail-closed."""
        self._require_device_scope(device, "voice:send")
        payload = self._clean_voice(body.get("voice"))
        handler = self.h.get("voice_note")
        if not callable(handler):
            raise RuntimeError("voice_note_unavailable")
        result = handler(payload=payload, device_id=str(device.get("id", "")))
        if not isinstance(result, dict):
            result = {}
        answer = {"ok": True, "mime": payload["mime"],
                  "bytes": len(payload["data"]), "duration_ms": payload["duration_ms"]}
        answer.update(result)
        return answer

    @property
    def pc_control(self) -> bool:
        return bool(self.settings.get("pc_control"))

    def set_pc_control(self, on: bool):
        self.settings["pc_control"] = bool(on)
        self._write(self.settings_file, self.settings)

    def pc_action(self, body: dict, device: dict) -> dict:
        if not isinstance(device, dict):
            raise PermissionError("هوية الجهاز المربوط مطلوبة للتحكم.")
        if not self.pc_control:
            raise PermissionError("التحكم العام من الموبايل مقفول. فعّله من الكمبيوتر أولًا.")
        action = str(body.get("action", ""))
        scopes = self._device_scopes(device)
        if "pc:control" not in scopes:
            # الصلاحيات المقسّمة: بدون النطاق الرئيسي لا يُنفَّذ للأمر إلا نطاقه
            # الفرعي الممنوح للجهاز صراحةً (ملفات/إدخال/طاقة/شاشة)، وأوامر
            # المراقبة القرائية (status/processes) تحتاج النطاق الرئيسي.
            action_scope = required_pc_scope(action)
            if not action_scope or action_scope not in scopes:
                raise PermissionError(f"هذا الجهاز لا يمتلك صلاحية: {action_scope or 'pc:control'}")
        fn = self.h.get("pc")
        if fn is None:
            if self._pc is None:
                self._pc = PcRemote()
            fn = self._pc.run
        data = body.get("data")
        arg = str(body.get("arg", ""))
        confirm_token = str(body.get("confirm_token", ""))

        def execute():
            if data is not None:
                return fn(action, arg, confirm_token, data=data)
            return fn(action, arg, confirm_token)

        # The same owner-wide ControlLock used by visual agents and session replay
        # serializes phone-originated actions that change desktop state. Each HTTP
        # request has its own owner so concurrent phone requests cannot re-enter.
        if self._control_lock is not None and action in _PC_LOCK_ACTIONS:
            owner = "pc-remote-" + secrets.token_hex(8)
            try:
                with self._control_lock.session(
                    owner, timeout=self._control_lock_timeout,
                    ttl=_PC_LOCK_TTL_SECONDS,
                ):
                    return execute()
            except TimeoutError:
                return {"ok": False, "message": "فيه مهمة تحكم تانية شغالة على الكمبيوتر؛ جرّب بعد انتهائها."}
        return execute()

    # ---------- أوامر الشات على الكمبيوتر ----------
    def qr_png(self, payload: str, path) -> str | None:
        try:
            import qrcode  # اختياري: pip install qrcode[pil]
        except ImportError:
            return None
        img = qrcode.make(payload)
        img.save(str(path))
        return str(path)

    def handle_command(self, text: str):
        """(reply, changed) أو None."""
        t = _norm(text)
        if re.match(r"^(?:فعل|شغل)\s+(?:ال)?ربط\s+(?:ال)?موبايل$", t):
            try:
                port = self.start()
            except (OSError, RuntimeError) as error:
                return f"ما قدرتش أشغّل ربط الموبايل: {error}", False
            if self.host in ("127.0.0.1", "::1", "localhost") and not self._host_explicit:
                return ("شغّلت خدمة الربط محليًا فقط؛ الوصول من الهاتف مقفول افتراضيًا. "
                        "جهّز شهادة TLS واضبط VEIO_LINK_HOST وVEIO_LINK_PUBLIC_HOST قبل الاقتران."), True
            scheme = self.scheme
            address = self.public_host or (local_ip() if self.host in ("0.0.0.0", "::") else self.host)
            suffix = " (HTTP غير مشفّر للتطوير على شبكة خاصة فقط)" if scheme == "http" else ""
            return (f"شغّلت ربط VEIO على {scheme}://{address}:{port}{suffix}. "
                    "لربط موبايل جديد اكتب: «اربط الموبايل»."), True
        if re.match(r"^(?:وقف|اقفل|عطل)\s+(?:ال)?ربط\s+(?:ال)?موبايل$", t):
            self.stop()
            return "وقفت ربط الموبايل. الأجهزة المربوطة بتفضل محفوظة لحد ما تفصلها.", True
        m_scope = re.match(r"^(?:فعل|فعّل|اسمح)\s+(?:صلاحيه\s+)?التحكم\s+(?:ل(?:ل)?|على)\s*(?:(?:ال)?موبايل|(?:ال)?جهاز)\s+(.+)$", t)
        if m_scope:
            try:
                updated = self.set_device_scope(m_scope.group(1).strip(), "pc:control", True)
            except ValueError as error:
                return str(error), False
            return f"فعّلت صلاحية التحكم في الكمبيوتر للجهاز {updated['name']} فقط. الصلاحيات: {', '.join(updated['scopes'])}.", True
        m_scope = re.match(r"^(?:وقف|اقفل|عطل|امنع)\s+(?:صلاحيه\s+)?التحكم\s+(?:ل(?:ل)?|على)\s*(?:(?:ال)?موبايل|(?:ال)?جهاز)\s+(.+)$", t)
        if m_scope:
            try:
                updated = self.set_device_scope(m_scope.group(1).strip(), "pc:control", False)
            except ValueError as error:
                return str(error), False
            return f"أوقفت صلاحية التحكم للجهاز {updated['name']} فقط.", True
        if re.match(r"^فعل\s+(?:ال)?تحكم\s+(?:في|ف)\s+(?:ال)?(?:كمبيوتر|جهاز|لابتوب)\s+(?:من|عن\s+طريق)\s+(?:ال)?موبايل$", t):
            self.set_pc_control(True)
            return ("فعّلت مفتاح التحكم العام من الموبايل. يجب منح صلاحية pc:control لكل جهاز على حدة "
                    "باستخدام الأمر: فعّل صلاحية التحكم للموبايل <اسم الجهاز>. "
                    "لقفل كل الأجهزة: «وقف التحكم في الكمبيوتر من الموبايل»."), True
        if re.match(r"^(?:وقف|اقفل|عطل)\s+(?:ال)?تحكم\s+(?:في|ف)\s+(?:ال)?(?:كمبيوتر|جهاز|لابتوب)\s+(?:من|عن\s+طريق)\s+(?:ال)?موبايل$", t):
            self.set_pc_control(False)
            return "قفلت التحكم في الكمبيوتر من الموبايل.", True
        if re.match(r"^(?:اربط|ربط)\s+(?:ال)?موبايل(?:\s+(?:بالكمبيوتر|بالجهاز))?$", t) or t in ("كود ربط الموبايل",):
            if not self.running:
                try:
                    self.start()
                except OSError as error:
                    return f"ما قدرتش أشغّل الربط: {error}", False
            try:
                info = self.new_pairing()
            except RuntimeError as error:
                self.stop()
                return str(error), False
            reply = (f"افتح تطبيق VEIO واعمل «ربط»، وادخل:\n• الكود: {info['code']}\n"
                     f"• العنوان: {info['scheme']}://{info['host']}:{info['port']}\n"
                     f"الكود صالح {info['ttl'] // 60} دقيقتين ولمرة واحدة.")
            if info["scheme"] == "http":
                reply += "\nتحذير: الاتصال غير مشفّر ومسموح فقط على شبكة خاصة موثوقة؛ لا تستخدمه عبر الإنترنت أو Tailscale."
            reply += "\nللوصول عن بُعد استخدم Tailscale/MagicDNS مع شهادة TLS تطابق اسم الجهاز. لا تفتح منفذ VEIO مباشرة على الإنترنت."
            png = self.qr_png(info["payload"], self.dir / "link_qr.png")
            if png:
                reply += "\nأو امسح الـ QR:\n[[LOKY_IMAGE|" + Path(png).resolve().as_uri() + "]]"
            else:
                reply += "\n(لعرض QR ثبّت: pip install qrcode[pil] — وإلا ادخل الكود يدويًا.)"
            return reply, True
        if re.match(r"^(?:اعرض|عرض|ايه|اي)\s+(?:ال)?اجهز[ةه]\s*(?:ال)?(?:مربوط[ةه]|موبايل)?$", t):
            devices = self.devices()
            if not devices:
                return "مفيش أجهزة مربوطة.", False
            lines = [f"{i}. {d['name']} (آخر اتصال {d['last_seen']})" for i, d in enumerate(devices, 1)]
            state = "شغّال" if self.running else "متوقف"
            return f"ربط الموبايل: {state}\n" + "\n".join(lines), False
        m = re.match(r"^افصل\s+(?:كل\s+(?:ال)?اجهز[ةه]|(?:ال)?جهاز\s+(.+))$", t)
        if m:
            count = self.revoke(m.group(1).strip() if m.group(1) else None)
            return (f"فصلت {count} جهاز." if count else "ما لقيتش جهاز بالاسم ده."), bool(count)
        m_any = re.match(r"^(?:فعل|فعّل|اسمح)\s+(?:صلاحيه\s+)?(?:ال)?(ملفات|كتابه|ادخال|طاقه|شاشه)\s+(?:ل(?:ل)?|على)\s*(?:(?:ال)?موبايل|(?:ال)?جهاز)\s+(.+)$", t)
        if m_any:
            scope = ARABIC_SCOPE_NAMES.get(m_any.group(1), "")
            try:
                updated = self.set_device_scope(m_any.group(2).strip(), scope, True)
            except ValueError as error:
                return str(error), False
            return f"فعّلت صلاحية {m_any.group(1)} للجهاز {updated['name']}. الصلاحيات: {', '.join(updated['scopes'])}.", True
        m_any = re.match(r"^(?:وقف|اقفل|عطل|امنع)\s+(?:صلاحيه\s+)?(?:ال)?(ملفات|كتابه|ادخال|طاقه|شاشه)\s+(?:ل(?:ل)?|على)\s*(?:(?:ال)?موبايل|(?:ال)?جهاز)\s+(.+)$", t)
        if m_any:
            scope = ARABIC_SCOPE_NAMES.get(m_any.group(1), "")
            try:
                updated = self.set_device_scope(m_any.group(2).strip(), scope, False)
            except ValueError as error:
                return str(error), False
            return f"أوقفت صلاحية {m_any.group(1)} للجهاز {updated['name']}.", True
        m_key = re.match(r"^(?:جدد)\s+(?:مفتاح\s+)?(?:توقيع\s+)?(?:ال)?جهاز\s+(.+)$", t)
        if m_key:
            try:
                rotated = self.rotate_signing_key(m_key.group(1).strip())
            except ValueError as error:
                return str(error), False
            return (f"جدّدت مفتاح توقيع الجهاز {rotated['name']}. المفتاح الجديد "
                    f"({rotated['signing_key_id']}): {rotated['signing_key']}\n"
                    f"المفتاح القديم يبقى شغّالًا {int(rotated['prev_key_grace_seconds']) // 60} دقيقة ثم يُرفض."), True
        return None


class _Handler(BaseHTTPRequestHandler):
    mgr: LinkManager
    timeout = 30
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):  # بلاش ضوضاء في الكونسول
        pass

    # ---- مساعدات ----
    def _send(self, code: int, body: dict):
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        if getattr(self.mgr, "scheme", "http") == "https":
            self.send_header("Strict-Transport-Security", "max-age=31536000")
        self.end_headers()
        self.wfile.write(raw)

    def _raw_body(self, limit: int | None = None) -> bytes:
        """اقرأ جسم الطلب مرة واحدة واخزّنه: يُستهلك للتحقق من التوقيع ثم للتحليل."""
        if self._raw is None:
            length = int(self.headers.get("Content-Length") or 0)
            if length < 0:
                length = 0
            if limit is not None and length > limit:
                raise ValueError("too_large")
            self._raw = self.rfile.read(length) if length else b""
        if limit is not None and len(self._raw) > limit:
            raise ValueError("too_large")
        return self._raw

    def _body(self, limit: int = MAX_BODY) -> dict:
        raw = self._raw_body(limit)
        data = json.loads(raw.decode("utf-8")) if raw else {}
        if not isinstance(data, dict):
            raise ValueError("bad_json")
        return data

    def _device(self):
        auth = self.headers.get("Authorization", "")
        device = self.mgr.auth(auth[7:].strip()) if auth.startswith("Bearer ") else None
        if device is None:
            return None
        if device.get("signing_key"):
            # جهاز يملك مفتاح توقيع: التوقيع إلزامي على كل طلب (fail-closed).
            # الأجهزة المربوطة قبل طبقة التوقيع تكمل بالمصادقة الحالية فقط.
            ok, reason = self.mgr.security.verify_request(
                device, method=self.command, path=urlparse(self.path).path,
                headers=self.headers, body=self._raw_body(MAX_BODY_SYNC),
                now=time.time())
            if not ok:
                raise RequestSignatureError(reason or "توقيع الطلب غير صالح.")
        return device

    def _dispatch(self, method: str):
        self._raw = None  # جسم كل طلب يُقرأ مرة واحدة (توقيع ثم تحليل)
        client_ip = self.client_address[0]
        if not is_local_client(client_ip, local_ip()) or not client_allowed_for_transport(
            client_ip, self.mgr.scheme, self.mgr.allow_insecure_lan
        ):
            return self._send(403, {"error": "الاتصال غير مسموح به لهذا النوع من النقل."})
        url = urlparse(self.path)
        route = url.path.rstrip("/")
        try:
            if method == "GET" and route == "/v1/ping":
                return self._send(200, {"app": "veio", "legacy_app": "loky", "v": 1, "name": "VEIO"})
            if method == "POST" and route == "/v1/pair":
                body = self._body()
                token, info = self.mgr._pair_with(body.get("code", ""), body.get("device_name", ""))
                if token is None:
                    return self._send(429 if info == "locked" else 401,
                                      {"error": "محاولات كتير، استنى دقيقة." if info == "locked" else "الكود غلط أو منتهي."})
                return self._send(200, {"token": token, "device_id": info["id"],
                                        "signing_key": info["signing_key"],
                                        "signing_key_id": info["signing_key_id"],
                                        "signing_version": 1})
            device = self._device()
            if device is None:
                return self._send(401, {"error": "غير مصرّح. اربط الجهاز من جديد."})
            if method == "POST" and route == "/v1/chat":
                self.mgr._require_device_scope(device, "chat")
                body = self._body(MAX_BODY_IMAGES)
                answer = self.mgr.chat(device, body.get("text", ""), mode=body.get("mode", "chat"),
                                       images=body.get("images"), history=body.get("history"),
                                       profile=body.get("profile", ""))
                return self._send(200, {"reply": answer})
            if method == "GET" and route == "/v1/history":
                self.mgr._require_device_scope(device, "history")
                limit = int((parse_qs(url.query).get("limit") or ["50"])[0])
                return self._send(200, {"messages": self.mgr.history(device["id"], limit)})
            if method == "GET" and route == "/v1/device/permissions":
                return self._send(200, self.mgr.device_permissions(device))
            if method == "GET" and route == "/v1/memory":
                self.mgr._require_device_scope(device, "memory:read")
                return self._send(200, {"facts": list(self.mgr.h["facts"]())})
            if method == "POST" and route == "/v1/memory":
                self.mgr._require_device_scope(device, "memory:write")
                return self._send(200, {"message": self.mgr.h["add_fact"](str(self._body().get("fact", "")))})
            if method == "POST" and route == "/v1/memory/delete":
                self.mgr._require_device_scope(device, "memory:write")
                return self._send(200, {"message": self.mgr.h["delete_fact"](str(self._body().get("keyword", "")))})
            if method == "GET" and route == "/v1/notifications":
                # نظام #21: سحب إشعارات محلية للرفيق — نطاق صريح غير افتراضي
                # يمنحه المالك للجهاز، والمعالج مسجل عند التطبيق وإلا 503.
                self.mgr._require_device_scope(device, "notifications:read")
                handler = self.mgr.h.get("notifications_recent")
                if not callable(handler):
                    return self._send(503, {"error": "مركز الإشعارات غير متاح هنا."})
                raw_limit = parse_qs(urlparse(self.path).query).get("limit", ["50"])
                try:
                    limit = max(1, min(int(str(raw_limit[0])), 100))
                except (TypeError, ValueError):
                    limit = 50
                items = handler(limit)
                return self._send(200, {"items": list(items or [])[:limit]})
            if method == "POST" and route == "/v1/voice":
                self.mgr._require_device_scope(device, "voice:send")
                handler = self.mgr.h.get("voice_note")
                if not callable(handler):
                    return self._send(503, {"error": "استقبال الرسائل الصوتية غير متاح هنا."})
                return self._send(200, self.mgr.voice_note(self._body(MAX_BODY_VOICE), device=device))
            if method == "POST" and route == "/v1/attachments":
                self.mgr._require_device_scope(device, "attachments:send")
                handler = self.mgr.h.get("attachments_save")
                if not callable(handler):
                    return self._send(503, {"error": "استقبال المرفقات غير متاح هنا."})
                return self._send(200, self.mgr.attachments_upload(self._body(MAX_BODY_ATTACHMENTS), device=device))
            if method == "GET" and route == "/v1/pc/status":
                pc_scopes = self.mgr._device_scopes(device)
                allowed = "pc:control" in pc_scopes or bool(pc_scopes & PC_DEVICE_SCOPES)
                return self._send(200, {"enabled": self.mgr.pc_control and allowed,
                                        "global_enabled": self.mgr.pc_control,
                                        "device_allowed": allowed,
                                        "categories": scope_categories(pc_scopes),
                                        "signing_required": bool(device.get("signing_key")),
                                        "macs": mac_addresses() if self.mgr.pc_control and allowed else []})
            if method == "POST" and route == "/v1/pc":
                return self._send(200, self.mgr.pc_action(self._body(MAX_BODY_PC), device=device))
            if method == "GET" and route == "/v1/study/sync":
                self.mgr._require_device_scope(device, "study:sync")
                handler = self.mgr.h.get("study_sync_export")
                if not callable(handler):
                    return self._send(503, {"error": "ميزة مزامنة الدراسة غير متاحة هنا."})
                return self._send(200, {"payload": handler()})
            if method == "POST" and route == "/v1/study/sync":
                self.mgr._require_device_scope(device, "study:sync")
                handler = self.mgr.h.get("study_sync_import")
                if not callable(handler):
                    return self._send(503, {"error": "ميزة مزامنة الدراسة غير متاحة هنا."})
                body = self._body(MAX_BODY_SYNC)
                return self._send(200, {"report": handler(body.get("payload", {}))})
            if method == "POST" and route == "/v1/unpair":
                self.mgr.revoke(device["id"])
                return self._send(200, {"ok": True})
            return self._send(404, {"error": "غير موجود."})
        except RequestSignatureError as error:
            return self._send(401, {"error": str(error)})
        except PermissionError as error:
            return self._send(403, {"error": str(error)})
        except ValueError as error:
            return self._send(400, {"error": str(error)})
        except RuntimeError as error:
            return self._send(503 if str(error) == "busy" else 500,
                              {"error": "LUNA مشغولة، حاول كمان لحظة." if str(error) == "busy" else str(error)[:300]})
        except Exception as error:  # ما نسيبش الخادم يقع بسبب طلب واحد
            from study_sync import SyncError
            if isinstance(error, SyncError):
                return self._send(400, {"error": str(error)})
            return self._send(500, {"error": f"خطأ في LUNA: {type(error).__name__}"})

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")
