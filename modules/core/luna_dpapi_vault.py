"""DPAPI-backed secrets vault for Windows (CurrentUser scope) — system #6.

Covers the audit gap for system 6 (security_governance):
"تخزين الأسرار عبر Windows Credential Manager/DPAPI".

Design:
- real DPAPI through ctypes (crypt32.dll) on Windows only, CurrentUser scope,
  with optional additional entropy bound into the ciphertext;
- fail-closed everywhere: outside Windows, or on any crypt failure, the vault
  raises DpapiError and never falls back to plaintext (لا نص مكشوف أبدًا) —
  the closed-failure behavior on other accounts is exactly what the audit asks;
- injectable low-level backend so tests run deterministically on any OS;
- bounded blob sizes, path-safe secret names, and atomic file writes.
"""

import base64
import os
import re
from pathlib import Path
from typing import Any

_MAGIC = b"LVDV"
_VERSION = 1
_HEADER_SIZE = len(_MAGIC) + 1
_MAX_SECRET_BYTES = 1_048_576
_MAX_ENTROPY_BYTES = 4_096
_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]{1,63}$")
_SUFFIX = ".secret"


class DpapiError(Exception):
    """خطأ مغلق مع كود سبب ثابت قابل للفحص الآلي."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def is_supported() -> bool:
    """DPAPI متاح على Windows فقط — لا مزيفات ولا بدائل نصية هنا."""
    return os.name == "nt"


def _build_real_backend() -> Any:
    """يبني خلفية ctypes حقيقية — تُستدعى على Windows فقط (os.name == 'nt')."""
    import ctypes
    from ctypes import wintypes

    class _CRYPTOAPI_BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]

    def make_blob(data: bytes):
        buffer = ctypes.create_string_buffer(bytes(data), len(data))
        blob = _CRYPTOAPI_BLOB(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_byte)))
        return blob, buffer

    class _RealBackend:
        def protect(self, data: bytes, entropy: bytes | None) -> bytes:
            crypt32 = ctypes.windll.crypt32
            in_blob, _in_keep = make_blob(data)
            out_blob = _CRYPTOAPI_BLOB()
            entropy_ref = None
            if entropy is not None:
                ent_blob, _ent_keep = make_blob(entropy)
                entropy_ref = ctypes.byref(ent_blob)
            ok = crypt32.CryptProtectData(
                ctypes.byref(in_blob), None, entropy_ref, None, None, 0x1, ctypes.byref(out_blob)
            )
            if not ok:
                raise DpapiError("crypt_protect_failed")
            try:
                return ctypes.string_at(out_blob.pbData, out_blob.cbData)
            finally:
                ctypes.windll.kernel32.LocalFree(out_blob.pbData)

        def unprotect(self, blob: bytes, entropy: bytes | None) -> bytes:
            crypt32 = ctypes.windll.crypt32
            in_blob, _in_keep = make_blob(blob)
            out_blob = _CRYPTOAPI_BLOB()
            entropy_ref = None
            if entropy is not None:
                ent_blob, _ent_keep = make_blob(entropy)
                entropy_ref = ctypes.byref(ent_blob)
            ok = crypt32.CryptUnprotectData(
                ctypes.byref(in_blob), None, entropy_ref, None, None, 0x1, ctypes.byref(out_blob)
            )
            if not ok:
                raise DpapiError("crypt_unprotect_failed")
            try:
                return ctypes.string_at(out_blob.pbData, out_blob.cbData)
            finally:
                ctypes.windll.kernel32.LocalFree(out_blob.pbData)

    return _RealBackend()


def _resolve_backend(backend: Any = None) -> Any:
    if backend is not None:
        return backend
    if os.name != "nt":
        return None
    return _build_real_backend()


def _validate_entropy(entropy: bytes | None) -> bytes | None:
    if entropy is None:
        return None
    if not isinstance(entropy, (bytes, bytearray)) or len(entropy) > _MAX_ENTROPY_BYTES:
        raise DpapiError("entropy_invalid")
    return bytes(entropy)


def protect(secret: bytes, *, entropy: bytes | None = None, backend: Any = None) -> bytes:
    """يحمي سرًا بـ DPAPI (CurrentUser) داخل إطار مخزن معنون — فشل مغلق."""
    if isinstance(secret, str) or not isinstance(secret, (bytes, bytearray)) or len(secret) > _MAX_SECRET_BYTES:
        raise DpapiError("secret_invalid")
    entropy = _validate_entropy(entropy)
    resolved = _resolve_backend(backend)
    if resolved is None:
        raise DpapiError("not_windows")
    ciphertext = resolved.protect(bytes(secret), entropy)
    return _MAGIC + bytes([_VERSION]) + ciphertext


def unprotect(blob: bytes, *, entropy: bytes | None = None, backend: Any = None) -> bytes:
    """يفك إطار المخزن ويفك تشفير DPAPI — أي عبث بالإطار يُرفض مغلقًا."""
    if isinstance(blob, str) or not isinstance(blob, (bytes, bytearray)) or len(blob) <= _HEADER_SIZE:
        raise DpapiError("blob_invalid")
    raw = bytes(blob)
    if raw[: len(_MAGIC)] != _MAGIC:
        raise DpapiError("blob_invalid")
    if raw[len(_MAGIC)] != _VERSION:
        raise DpapiError("blob_version_unsupported")
    entropy = _validate_entropy(entropy)
    resolved = _resolve_backend(backend)
    if resolved is None:
        raise DpapiError("not_windows")
    return resolved.unprotect(raw[_HEADER_SIZE:], entropy)


def protect_text(secret_text: str, *, entropy: bytes | None = None, backend: Any = None) -> str:
    """يحمي نصًا ويعيد base64 للسجلات النصية — الإطار نفسه مغلق."""
    if not isinstance(secret_text, str):
        raise DpapiError("secret_invalid")
    blob = protect(secret_text.encode("utf-8"), entropy=entropy, backend=backend)
    return base64.b64encode(blob).decode("ascii")


def unprotect_text(token: str, *, entropy: bytes | None = None, backend: Any = None) -> str:
    """يفك base64 ثم DPAPI ويعيد النص — أي token تالف يُرفض مغلقًا."""
    if not isinstance(token, str):
        raise DpapiError("blob_invalid")
    try:
        blob = base64.b64decode(token, validate=True)
    except (ValueError, TypeError):
        raise DpapiError("blob_invalid")
    return unprotect(blob, entropy=entropy, backend=backend).decode("utf-8")


class SecretVault:
    """مخزن أسماء → أسرار بملفات DPAPI — كتابة ذرية وأسماء آمنة وفشل مغلق."""

    def __init__(self, directory: Path, *, backend: Any = None, entropy: bytes | None = None) -> None:
        self._dir = Path(directory)
        self._backend = backend
        self._entropy = _validate_entropy(entropy)

    def _blob_path(self, name: str) -> Path:
        if not isinstance(name, str) or not _NAME_RE.fullmatch(name):
            raise DpapiError("name_invalid")
        return self._dir / (name + _SUFFIX)

    def set_secret(self, name: str, secret: bytes | str) -> None:
        """يحفظ سرًا باسم آمن عبر كتابة ذرية (tmp ثم replace) — بلا نص مكشوف على القرص."""
        path = self._blob_path(name)
        data = secret.encode("utf-8") if isinstance(secret, str) else bytes(secret)
        blob = protect(data, entropy=self._entropy, backend=self._backend)
        self._dir.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(blob)
        tmp.replace(path)

    def get_secret(self, name: str) -> bytes:
        """يقرأ سرًا ويفك تشفيره — غياب الملف أو عبثه فشل مغلق."""
        path = self._blob_path(name)
        if not path.is_file():
            raise DpapiError("secret_missing")
        return unprotect(path.read_bytes(), entropy=self._entropy, backend=self._backend)

    def delete_secret(self, name: str) -> bool:
        path = self._blob_path(name)
        if not path.is_file():
            return False
        path.unlink()
        return True

    def list_names(self) -> tuple[str, ...]:
        """يسرد الأسماء الصالحة فقط — أي ملف باسم غير مطابق يُتجاهل صامتًا."""
        if not self._dir.is_dir():
            return ()
        names: list[str] = []
        for path in sorted(self._dir.glob("*" + _SUFFIX)):
            base = path.name[: -len(_SUFFIX)]
            if _NAME_RE.fullmatch(base):
                names.append(base)
        return tuple(names)


__all__ = [
    "DpapiError",
    "SecretVault",
    "is_supported",
    "protect",
    "unprotect",
    "protect_text",
    "unprotect_text",
]

