# -*- coding: utf-8 -*-
"""تخزين الأسرار عبر Windows Credential Manager / DPAPI — نظام #6 (security_governance).

يكمل هذا المخزن البند الناقص في سجل التدقيق: «تخزين الأسرار عبر Windows
Credential Manager/DPAPI». التصميم:

- الخلفية الافتراضية على Windows هي Credential Manager (advapi32 عبر ctypes:
  CredWriteW/CredReadW/CredDeleteW/CredEnumerateW) بلا أي ملف نصي.
- خلفية ثانية صريحة: ملف DPAPI لكل سر، يعيد استخدام دوال التشفير الموجودة
  في «modules/core/integrations/luna_oauth.py» (_dpapi_encrypt/_dpapi_decrypt)
  مع حماية المسار نفسها المستخدمة في مخزن اعتماديات التطبيقات
  (path_lock + has_reparse_component + كتابة ذرية بديلة 0600).
- حارس منصات صريح: خارج Windows لا يوجد مسار حفظ افتراضي إطلاقًا؛ كل عملية
  ترفض برسالة عربية (fail-closed) ولا يُكتب أي سر كنص صريح مهما كان الطلب.
- لا تسجيل ولا إرجاع لقيم الأسرار؛ الواجهة تعرض الأسماء والحالة فقط.
"""
from __future__ import annotations

import ctypes
import os
import re
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any, Callable

try:
    from modules.foundation.path_safety import has_reparse_component, path_lock
except ImportError:  # pragma: no cover - استيراد مسطح تاريخي
    from path_safety import has_reparse_component, path_lock  # type: ignore[no-redef]

__all__ = [
    "BACKEND_CREDMAN", "BACKEND_DPAPI_FILE",
    "SecretVaultError", "SecretVaultUnavailable",
    "CRED_MAX_BLOB_BYTES", "MAX_DPAPI_FILE_BYTES", "VAULT_MAGIC", "CRED_TARGET_PREFIX",
    "validate_secret_name", "validate_secret_value",
    "default_vault_root", "describe_platform_support",
    "CredentialManagerBackend", "DpapiFileBackend", "SecretVault", "default_vault",
]

BACKEND_CREDMAN = "credential_manager"
BACKEND_DPAPI_FILE = "dpapi_file"

CRED_TARGET_PREFIX = "LUNA_VEIO_SECRET_"
CRED_MAX_BLOB_BYTES = 5 * 512          # حد Windows لبقايا GENERIC Credential
MAX_DPAPI_FILE_BYTES = 1024 * 1024
VAULT_MAGIC = b"LUNA-SECRET-VAULT-1:"

_SECRET_NAME_RE = re.compile("^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_MAX_SECRET_CHARS = 16384


class SecretVaultError(RuntimeError):
    """تعذر تخزين السر أو استرجاعه بأمان."""


class SecretVaultUnavailable(SecretVaultError):
    """لا توجد خلفية تخزين آمنة على هذه المنصة — الرفض مقصود (fail-closed)."""


def validate_secret_name(name: str) -> str:
    """اسم سر صارم: لاتيني/أرقام/._- فقط — يمنع أي هروب في أسماء الأهداف."""
    key = str(name or "").strip()
    if not _SECRET_NAME_RE.fullmatch(key):
        raise SecretVaultError("اسم السر غير صالح (حروف لاتينية وأرقام و._- فقط، حتى 128 محرفًا).")
    return key


def validate_secret_value(value: str) -> bytes:
    """قيمة سر صارمة: غير فارغة، بلا محارف تحكم، ضمن حد الحجم — تُرجع بايتات UTF-8."""
    secret = str(value or "")
    if not secret.strip():
        raise SecretVaultError("قيمة السر مطلوبة.")
    if len(secret) > _MAX_SECRET_CHARS or any(ord(ch) < 32 for ch in secret):
        raise SecretVaultError("قيمة السر طويلة جدًا أو تحتوي محارف تحكم غير مسموحة.")
    return secret.encode("utf-8")


def default_vault_root(env=None) -> Path:
    """جذر التخزين لخلفية ملفات DPAPI (نفس اعتبارات مخزن اعتماديات التطبيقات)."""
    values = os.environ if env is None else env
    if os.name == "nt":
        base = str(values.get("LOCALAPPDATA", "") or "").strip()
        if not base:
            raise SecretVaultError("تعذر تحديد مجلد LOCALAPPDATA لتخزين الأسرار.")
        return Path(base).expanduser() / "VEIO" / "secret_vault"
    base = str(values.get("XDG_CONFIG_HOME", "") or "").strip()
    root = Path(base).expanduser() if base else Path.home() / ".config"
    return root / "veio" / "secret_vault"


def _load_dpapi_pair():
    """إعادة استخدام دوال DPAPI الموجودة في luna_oauth — بلا إعادة تنفيذ تشفير."""
    try:
        from modules.core.integrations.luna_oauth import _dpapi_decrypt, _dpapi_encrypt
    except ImportError:  # pragma: no cover - استيراد مسطح تاريخي
        from luna_oauth import _dpapi_decrypt, _dpapi_encrypt  # type: ignore[no-redef]
    return _dpapi_encrypt, _dpapi_decrypt


def _load_credential_manager_api() -> dict:
    """تحميل advapi32 كسولًا وتجهيز عمليات Credential Manager على مستوى bytes/str.

    بنية CREDENTIALW/FILETIME معرفة محليًا وفق واجهة Windows الرسمية؛ الدوال
    المرجعة بدائية (target + bytes) لتسهيل التمحيص وحقن بدائل الاختبار.
    """
    if os.name != "nt":
        raise SecretVaultUnavailable(
            "مدير بيانات اعتماد Windows متاح على Windows فقط؛ لن يُحفظ أي سر كنص صريح."
        )
    from ctypes import wintypes

    class FileTime(ctypes.Structure):
        _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]

    class CredentialW(ctypes.Structure):
        _fields_ = [
            ("Flags", wintypes.DWORD),
            ("Type", wintypes.DWORD),
            ("TargetName", wintypes.LPWSTR),
            ("Comment", wintypes.LPWSTR),
            ("LastWritten", FileTime),
            ("CredentialBlobSize", wintypes.DWORD),
            ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
            ("Persist", wintypes.DWORD),
            ("AttributeCount", wintypes.DWORD),
            ("Attributes", ctypes.c_void_p),
            ("TargetAlias", wintypes.LPWSTR),
            ("UserName", wintypes.LPWSTR),
        ]

    advapi32 = ctypes.WinDLL("Advapi32", use_last_error=True)
    advapi32.CredWriteW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(CredentialW)]
    advapi32.CredWriteW.restype = wintypes.BOOL
    advapi32.CredReadW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
        ctypes.POINTER(ctypes.POINTER(CredentialW)),
    ]
    advapi32.CredReadW.restype = wintypes.BOOL
    advapi32.CredDeleteW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD]
    advapi32.CredDeleteW.restype = wintypes.BOOL
    advapi32.CredEnumerateW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
        ctypes.POINTER(ctypes.POINTER(ctypes.POINTER(CredentialW))),
    ]
    advapi32.CredEnumerateW.restype = wintypes.BOOL
    advapi32.CredFree.argtypes = [ctypes.c_void_p]
    advapi32.CredFree.restype = None

    CRED_TYPE_GENERIC = 1
    CRED_PERSIST_LOCAL_MACHINE = 2
    ERROR_NOT_FOUND = 1168

    def write(target: str, blob: bytes) -> None:
        buffer = ctypes.create_string_buffer(bytes(blob), len(blob))
        credential = CredentialW()
        credential.Flags = 0
        credential.Type = CRED_TYPE_GENERIC
        credential.TargetName = target
        credential.Comment = "LUNA/VEIO secret vault"
        credential.LastWritten = FileTime(0, 0)
        credential.CredentialBlobSize = len(blob)
        credential.CredentialBlob = ctypes.cast(buffer, ctypes.POINTER(ctypes.c_ubyte))
        credential.Persist = CRED_PERSIST_LOCAL_MACHINE
        credential.AttributeCount = 0
        credential.Attributes = None
        credential.TargetAlias = None
        credential.UserName = None
        if not advapi32.CredWriteW(target, CRED_TYPE_GENERIC, ctypes.byref(credential)):
            raise OSError(ctypes.get_last_error(), "CredWriteW failed")

    def read(target: str):
        pointer = ctypes.POINTER(CredentialW)()
        if not advapi32.CredReadW(target, CRED_TYPE_GENERIC, 0, ctypes.byref(pointer)):
            code = ctypes.get_last_error()
            if code == ERROR_NOT_FOUND:
                return None
            raise OSError(code, "CredReadW failed")
        try:
            credential = pointer.contents
            size = int(credential.CredentialBlobSize)
            if size <= 0:
                return b""
            return ctypes.string_at(credential.CredentialBlob, size)
        finally:
            advapi32.CredFree(pointer)

    def delete(target: str) -> bool:
        if advapi32.CredDeleteW(target, CRED_TYPE_GENERIC, 0):
            return True
        code = ctypes.get_last_error()
        if code == ERROR_NOT_FOUND:
            return False
        raise OSError(code, "CredDeleteW failed")

    def enumerate_targets(prefix_filter: str) -> list:
        count = wintypes.DWORD(0)
        credentials = ctypes.POINTER(ctypes.POINTER(CredentialW))()
        if not advapi32.CredEnumerateW(prefix_filter, 0, ctypes.byref(count), ctypes.byref(credentials)):
            code = ctypes.get_last_error()
            if code == ERROR_NOT_FOUND:
                return []
            raise OSError(code, "CredEnumerateW failed")
        try:
            total = int(count.value)
            targets: list = []
            for index in range(total):
                entry = credentials[index].contents
                if entry.TargetName:
                    targets.append(str(entry.TargetName))
            return targets
        finally:
            advapi32.CredFree(credentials)

    return {"write": write, "read": read, "delete": delete, "enumerate": enumerate_targets}


class CredentialManagerBackend:
    """خلفية Windows Credential Manager — الحفظ داخل خزنة النظام بلا ملفات."""

    def __init__(
        self,
        *,
        primitives: dict | None = None,
        target_prefix: str = CRED_TARGET_PREFIX,
    ) -> None:
        """primitives: حقن للاختبار (write/read/delete/enumerate) — الإفتراضي advapi32 الحقيقي."""
        self._primitives = primitives
        self._target_prefix = str(target_prefix or CRED_TARGET_PREFIX)
        self._api: dict | None = None
        self._lock = threading.Lock()

    def _windows(self) -> dict:
        if self._primitives is not None:
            return self._primitives
        with self._lock:
            if self._api is None:
                self._api = _load_credential_manager_api()
            return self._api

    def _target(self, name: str) -> str:
        return self._target_prefix + name

    def write(self, name: str, data: bytes) -> None:
        if len(data) > CRED_MAX_BLOB_BYTES:
            raise SecretVaultError(
                "حجم السر يتجاوز حد مدير بيانات الاعتماد (2560 بايت)؛ استخدم الخلفية dpapi_file."
            )
        api = self._windows()
        try:
            api["write"](self._target(name), bytes(data))
        except SecretVaultError:
            raise
        except Exception as exc:
            raise SecretVaultError(
                "تعذر حفظ السر في مدير بيانات الاعتماد (" + type(exc).__name__ + ")."
            ) from None

    def read(self, name: str) -> bytes | None:
        api = self._windows()
        try:
            return api["read"](self._target(name))
        except SecretVaultError:
            raise
        except Exception as exc:
            raise SecretVaultError(
                "تعذر قراءة السر من مدير بيانات الاعتماد (" + type(exc).__name__ + ")."
            ) from None

    def delete(self, name: str) -> bool:
        api = self._windows()
        try:
            return bool(api["delete"](self._target(name)))
        except SecretVaultError:
            raise
        except Exception as exc:
            raise SecretVaultError(
                "تعذر حذف السر من مدير بيانات الاعتماد (" + type(exc).__name__ + ")."
            ) from None

    def list_names(self) -> tuple:
        api = self._windows()
        try:
            targets = api["enumerate"](self._target_prefix + "*")
        except SecretVaultError:
            raise
        except Exception as exc:
            raise SecretVaultError(
                "تعذر تعداد أسماء الأسرار (" + type(exc).__name__ + ")."
            ) from None
        prefix_len = len(self._target_prefix)
        names: list = []
        for target in targets:
            text = str(target or "")
            if text.startswith(self._target_prefix):
                name = text[prefix_len:]
                if name:
                    names.append(name)
        return tuple(sorted(set(names)))


class DpapiFileBackend:
    """خلفية ملف DPAPI لكل سر — تعيد استخدام تشفير luna_oauth وحماية المسار المركزية."""

    def __init__(self, root=None, *, env=None, protector=None, unprotector=None) -> None:
        """protector/unprotector: حقن للاختبار أو مزود تشفير بديل صريح من جهة المالك."""
        self.env = os.environ if env is None else env
        self.root = Path(root).expanduser() if root is not None else default_vault_root(self.env)
        self._protector = protector
        self._unprotector = unprotector

    def _protect(self, payload: bytes) -> bytes:
        if self._protector is not None:
            return bytes(self._protector(payload))
        if os.name != "nt":
            raise SecretVaultUnavailable("تشفير DPAPI متاح على Windows فقط؛ لن يُحفظ أي سر كنص صريح.")
        try:
            encrypt, _ = _load_dpapi_pair()
            return bytes(encrypt(payload))
        except SecretVaultError:
            raise
        except Exception as exc:
            raise SecretVaultError("تعذر تشفير السر عبر DPAPI (" + type(exc).__name__ + ").") from None

    def _unprotect(self, payload: bytes) -> bytes:
        if self._unprotector is not None:
            return bytes(self._unprotector(payload))
        if os.name != "nt":
            raise SecretVaultUnavailable("فك تشفير DPAPI متاح على Windows فقط.")
        try:
            _, decrypt = _load_dpapi_pair()
            return bytes(decrypt(payload))
        except SecretVaultError:
            raise
        except Exception as exc:
            raise SecretVaultError("تعذر فك تشفير السر عبر DPAPI (" + type(exc).__name__ + ").") from None

    def _path_for(self, name: str) -> Path:
        return self.root / (name + ".bin")

    @staticmethod
    def _assert_path_safe(path: Path) -> None:
        if has_reparse_component(path):
            raise SecretVaultError(
                "مسار مخزن الأسرار يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه؛ تم رفض الوصول."
            )

    def write(self, name: str, data: bytes) -> None:
        path = self._path_for(name)
        self._assert_path_safe(path)
        payload = VAULT_MAGIC + self._protect(bytes(data))
        if len(payload) > MAX_DPAPI_FILE_BYTES:
            raise SecretVaultError("السر المشفر يتجاوز حد الحجم المسموح.")
        self.root.mkdir(parents=True, exist_ok=True)
        self._assert_path_safe(path)
        temporary: Path | None = None
        try:
            try:
                os.chmod(self.root, 0o700)
            except OSError:
                pass
            fd, raw_temp = tempfile.mkstemp(prefix=".secret-", suffix=".tmp", dir=str(self.root))
            temporary = Path(raw_temp)
            try:
                os.chmod(temporary, 0o600)
            except OSError:
                pass
            with os.fdopen(fd, "wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            self._assert_path_safe(path)
            os.replace(temporary, path)
            try:
                os.chmod(path, 0o600)
            except OSError:
                pass
        except SecretVaultError:
            raise
        except Exception as exc:
            raise SecretVaultError("تعذر حفظ السر المشفر (" + type(exc).__name__ + ").") from None
        finally:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass

    def read(self, name: str) -> bytes | None:
        path = self._path_for(name)
        self._assert_path_safe(path)
        if not path.exists():
            return None
        with path_lock(path):
            self._assert_path_safe(path)
            try:
                if not path.is_file() or path.stat().st_size > MAX_DPAPI_FILE_BYTES:
                    raise SecretVaultError("ملف السر غير صالح أو تجاوز حد الحجم.")
                raw = path.read_bytes()
            except SecretVaultError:
                raise
            except OSError as exc:
                raise SecretVaultError("تعذر قراءة ملف السر (" + type(exc).__name__ + ").") from None
        if not raw.startswith(VAULT_MAGIC):
            raise SecretVaultError("صيغة ملف السر غير معروفة؛ لم يُحمَّل أي سر.")
        return self._unprotect(raw[len(VAULT_MAGIC):])

    def delete(self, name: str) -> bool:
        path = self._path_for(name)
        self._assert_path_safe(path)
        if not path.exists():
            return False
        try:
            path.unlink()
        except OSError as exc:
            raise SecretVaultError("تعذر حذف ملف السر (" + type(exc).__name__ + ").") from None
        return True

    def list_names(self) -> tuple:
        self._assert_path_safe(self.root)
        if not self.root.exists():
            return ()
        names: list = []
        for entry in sorted(self.root.iterdir()):
            if entry.is_file() and entry.name.endswith(".bin"):
                names.append(entry.name[:-4])
        return tuple(names)


class SecretVault:
    """الواجهة الموحدة: أسماء صارمة، قيم بلا نص صريح خارج الذاكرة، ورفض مقصود خارج Windows."""

    def __init__(self, backend=None, *, prefer: str | None = None, env=None) -> None:
        if backend is not None:
            self._backend = backend
            self._mode = "injected"
            return
        if os.name != "nt":
            self._backend = None
            self._mode = "unavailable"
            return
        if prefer == BACKEND_DPAPI_FILE:
            self._backend = DpapiFileBackend(env=env)
            self._mode = BACKEND_DPAPI_FILE
        else:
            self._backend = CredentialManagerBackend()
            self._mode = BACKEND_CREDMAN

    @property
    def backend_mode(self) -> str:
        """وضع الخلفية: credential_manager أو dpapi_file أو injected أو unavailable."""
        return self._mode

    def _require_backend(self):
        if self._backend is None:
            raise SecretVaultUnavailable(
                "تخزين الأسرار يعتمد Windows Credential Manager/DPAPI؛ "
                "خارج Windows لا يوجد مسار آمن افتراضي ولم يُحفظ أي سر (fail-closed)."
            )
        return self._backend

    def set_secret(self, name: str, value: str) -> None:
        """يخزّن سرًا جديدًا أو يستبدل القائم — بلا أي مسار نص صريح."""
        key = validate_secret_name(name)
        data = validate_secret_value(value)
        self._require_backend().write(key, data)

    def get_secret(self, name: str) -> str | None:
        """يُرجع قيمة السر أو None إن لم يوجد — القيمة لا تُسجل ولا تُطبع."""
        key = validate_secret_name(name)
        data = self._require_backend().read(key)
        if data is None:
            return None
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError:
            raise SecretVaultError("قيمة السر المخزنة ليست نص UTF-8 صالحًا.") from None

    def delete_secret(self, name: str) -> bool:
        """يحذف السر؛ يُرجع True فقط إن كان موجودًا فعلًا."""
        return bool(self._require_backend().delete(validate_secret_name(name)))

    def has_secret(self, name: str) -> bool:
        return self.get_secret(name) is not None

    def list_secret_names(self) -> tuple:
        """أسماء الأسرار فقط — لا قيم أبدًا."""
        return self._require_backend().list_names()


def default_vault() -> SecretVault:
    """الخزانة الافتراضية: Credential Manager على Windows، ورفض صريح خارجه."""
    return SecretVault()


def describe_platform_support() -> dict:
    """حالة دعم المنصة للواجهة والتشخيص — لا يفتح أي سر ولا يلمس الخزنة."""
    on_windows = os.name == "nt"
    return {
        "platform": sys.platform,
        "windows": on_windows,
        "credential_manager": on_windows,
        "dpapi": on_windows,
        "default_backend": (BACKEND_CREDMAN if on_windows else None),
        "fail_closed_off_windows": True,
    }
