# -*- coding: utf-8 -*-
"""Per-user encrypted credential store for VEIO app and model connections.

Windows uses the current user's DPAPI. No plaintext fallback is allowed. The
store only persists environment-variable names and secret values in one
authenticated DPAPI blob; callers receive names/status, never secret listings.
لا يتم حفظ أي سر كنص صريح في أي ملف أو سجل: القيم تُشفَّر عبر DPAPI فقط.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, MutableMapping

from modules.foundation.path_safety import has_reparse_component, path_lock

_MAGIC = b"VEIO-APP-CREDENTIALS-1:"
_MAX_STORE_BYTES = 512 * 1024
_ENV_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,127}$")


class AppCredentialError(RuntimeError):
    """A credential could not be safely stored or retrieved."""


def _platform_name() -> str:
    """Return the platform marker without requiring tests to mutate os.name."""
    return os.name


def default_credential_root(env=None) -> Path:
    values = os.environ if env is None else env
    if _platform_name() == "nt":
        base = str(values.get("LOCALAPPDATA", "") or "").strip()
        if not base:
            raise AppCredentialError("تعذر تحديد مجلد LOCALAPPDATA لتخزين بيانات الاتصال.")
        return Path(base).expanduser() / "VEIO" / "credentials"
    base = str(values.get("XDG_CONFIG_HOME", "") or "").strip()
    root = Path(base).expanduser() if base else Path.home() / ".config"
    return root / "veio" / "credentials"


class AppCredentialStore:
    """DPAPI-backed storage for API keys and OAuth client credentials."""

    def __init__(
        self,
        root: str | Path | None = None,
        *,
        env=None,
        protector=None,
        unprotector=None,
    ) -> None:
        self.env = os.environ if env is None else env
        self.root = Path(root).expanduser() if root is not None else default_credential_root(self.env)
        self.path = self.root / "apps.bin"
        self._lock = path_lock(self.path)
        self._protector = protector
        self._unprotector = unprotector

    @staticmethod
    def _validate_name(name: str) -> str:
        key = str(name or "").strip()
        if not _ENV_NAME.fullmatch(key):
            raise AppCredentialError("اسم متغير البيئة غير صالح.")
        return key

    def _protect(self, payload: bytes) -> bytes:
        if self._protector is not None:
            return self._protector(payload)
        if _platform_name() != "nt":
            raise AppCredentialError("تخزين مفاتيح التطبيقات يتطلب Windows DPAPI؛ لم يتم حفظ أي سر كنص صريح.")
        try:
            try:
                from .luna_oauth import _dpapi_encrypt
            except ImportError:
                # Compatibility with legacy consumers importing this as a flat module.
                from luna_oauth import _dpapi_encrypt
            return _dpapi_encrypt(payload)
        except Exception as exc:
            raise AppCredentialError(f"تعذر تشفير بيانات التطبيق ({type(exc).__name__}).") from None

    def _unprotect(self, payload: bytes) -> bytes:
        if self._unprotector is not None:
            return self._unprotector(payload)
        if _platform_name() != "nt":
            raise AppCredentialError("هذا المخزن مشفر بـWindows DPAPI ولا يمكن فتحه على هذا النظام.")
        try:
            try:
                from .luna_oauth import _dpapi_decrypt
            except ImportError:
                # Compatibility with legacy consumers importing this as a flat module.
                from luna_oauth import _dpapi_decrypt
            return _dpapi_decrypt(payload)
        except Exception as exc:
            raise AppCredentialError(f"تعذر فك تشفير بيانات التطبيق ({type(exc).__name__}).") from None

    def _assert_path_safe(self) -> None:
        if has_reparse_component(self.path):
            raise AppCredentialError("مسار بيانات التطبيقات يحتوي رابط رمزي أو نقطة إعادة توجيه؛ تم رفض الوصول.")

    def _read(self) -> dict[str, str]:
        with self._lock:
            return self._read_unlocked()

    def _read_unlocked(self) -> dict[str, str]:
        self._assert_path_safe()
        if not self.path.exists():
            return {}
        try:
            if not self.path.is_file() or self.path.stat().st_size > _MAX_STORE_BYTES:
                raise AppCredentialError("ملف بيانات التطبيقات غير صالح أو تجاوز حد الحجم.")
            raw = self.path.read_bytes()
            if not raw.startswith(_MAGIC):
                raise AppCredentialError("صيغة مخزن بيانات التطبيقات غير معروفة؛ لم يتم تحميل أي مفتاح.")
            payload = self._unprotect(raw[len(_MAGIC):])
            data = json.loads(payload.decode("utf-8"))
        except AppCredentialError:
            raise
        except Exception as exc:
            raise AppCredentialError(f"تعذر قراءة بيانات التطبيقات ({type(exc).__name__}).") from None
        if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("secrets"), dict):
            raise AppCredentialError("بنية مخزن بيانات التطبيقات غير مدعومة.")
        values: dict[str, str] = {}
        for name, value in data["secrets"].items():
            key = self._validate_name(name)
            if not isinstance(value, str) or not value:
                raise AppCredentialError("وجدت قيمة اعتماد غير صالحة؛ لم يتم تحميل المخزن.")
            values[key] = value
        return values

    def _write(self, values: dict[str, str]) -> None:
        with self._lock:
            self._write_unlocked(values)

    def _write_unlocked(self, values: dict[str, str]) -> None:
        self._assert_path_safe()
        self.root.mkdir(parents=True, exist_ok=True)
        self._assert_path_safe()
        payload = json.dumps(
            {"version": 1, "secrets": values},
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
        if len(payload) > _MAX_STORE_BYTES:
            raise AppCredentialError("بيانات الاعتماد تجاوزت حد الحجم.")
        protected = _MAGIC + self._protect(payload)
        temporary = None
        try:
            try:
                os.chmod(self.root, 0o700)
            except OSError:
                pass
            fd, raw_temp = tempfile.mkstemp(prefix=".apps-", suffix=".tmp", dir=str(self.root))
            temporary = Path(raw_temp)
            try:
                os.chmod(temporary, 0o600)
            except OSError:
                pass
            with os.fdopen(fd, "wb") as stream:
                stream.write(protected)
                stream.flush()
                os.fsync(stream.fileno())
            self._assert_path_safe()
            os.replace(temporary, self.path)
            try:
                os.chmod(self.path, 0o600)
            except OSError:
                pass
        except AppCredentialError:
            raise
        except Exception as exc:
            raise AppCredentialError(f"تعذر حفظ بيانات الاتصال ({type(exc).__name__}).") from None
        finally:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass

    def set_secret(self, name: str, value: str, *, env: MutableMapping[str, str] | None = None) -> None:
        key = self._validate_name(name)
        secret = str(value or "").strip()
        if not secret:
            raise AppCredentialError("قيمة المفتاح مطلوبة.")
        if len(secret) > 16384 or any(ord(ch) < 32 for ch in secret):
            raise AppCredentialError("قيمة المفتاح طويلة أو تحتوي محارف غير مسموحة.")
        with self._lock:
            values = self._read()
            values[key] = secret
            self._write(values)
            target = self.env if env is None else env
            target[key] = secret

    def get_secret(self, name: str) -> str | None:
        key = self._validate_name(name)
        with self._lock:
            return self._read().get(key)

    def delete_secret(self, name: str, *, env: MutableMapping[str, str] | None = None) -> bool:
        key = self._validate_name(name)
        with self._lock:
            values = self._read()
            existed = key in values
            values.pop(key, None)
            if values:
                self._write(values)
            elif self.path.exists():
                self._assert_path_safe()
                try:
                    self.path.unlink()
                except OSError:
                    raise AppCredentialError("تعذر حذف بيانات الاتصال من الجهاز.") from None
            target = self.env if env is None else env
            target.pop(key, None)
            return existed

    def load_into(self, target: MutableMapping[str, str] | None = None) -> tuple[str, ...]:
        """Restore only named environment variables; return names, never secret values."""
        with self._lock:
            values = self._read()
            destination = self.env if target is None else target
            for name, value in values.items():
                destination[name] = value
            return tuple(sorted(values))

    def has_secret(self, name: str) -> bool:
        return bool(self.get_secret(name))

    def list_names(self) -> tuple[str, ...]:
        return tuple(sorted(self._read()))
