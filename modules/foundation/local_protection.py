"""Current-user Windows DPAPI protection for locally indexed archive text.

The archive stores document names, paths and hashes as local metadata. Extracted
document text is different: it can contain private information, so persistent
content is encrypted with Windows DPAPI before it enters SQLite.

DPAPI protection is scoped to the current Windows user profile. It is not a
portable backup format and this module deliberately has no plaintext fallback.
"""
from __future__ import annotations

import ctypes
import os
from ctypes import wintypes


class LocalProtectionUnavailable(RuntimeError):
    """Raised when the operating system cannot protect local archive content."""


class WindowsDpapiProtector:
    """Encrypt/decrypt bytes using CryptProtectData for the current Windows user."""

    _CRYPTPROTECT_UI_FORBIDDEN = 0x01
    _DESCRIPTION = "VEIO local archive content"

    def __init__(self) -> None:
        if os.name != "nt":
            raise LocalProtectionUnavailable(
                "Encrypted persistent archive content requires Windows DPAPI."
            )

    @staticmethod
    def _data_blob(data: bytes):
        class DATA_BLOB(ctypes.Structure):
            _fields_ = [
                ("cbData", wintypes.DWORD),
                ("pbData", ctypes.POINTER(ctypes.c_ubyte)),
            ]

        if not isinstance(data, bytes):
            raise TypeError("DPAPI input must be bytes.")
        buffer = ctypes.create_string_buffer(data, max(1, len(data)))
        blob = DATA_BLOB(
            len(data),
            ctypes.cast(buffer, ctypes.POINTER(ctypes.c_ubyte)),
        )
        return DATA_BLOB, buffer, blob

    @staticmethod
    def _free_local(pointer) -> None:
        if pointer:
            kernel32 = ctypes.WinDLL("Kernel32", use_last_error=True)
            kernel32.LocalFree.argtypes = [ctypes.c_void_p]
            kernel32.LocalFree.restype = ctypes.c_void_p
            kernel32.LocalFree(ctypes.cast(pointer, ctypes.c_void_p))

    def protect(self, plaintext: bytes) -> bytes:
        if os.name != "nt":
            raise LocalProtectionUnavailable("Windows DPAPI is unavailable.")
        DATA_BLOB, input_buffer, input_blob = self._data_blob(plaintext)
        output_blob = DATA_BLOB()
        crypt32 = ctypes.WinDLL("Crypt32", use_last_error=True)
        crypt32.CryptProtectData.argtypes = [
            ctypes.POINTER(DATA_BLOB),
            wintypes.LPCWSTR,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            wintypes.DWORD,
            ctypes.POINTER(DATA_BLOB),
        ]
        crypt32.CryptProtectData.restype = wintypes.BOOL
        try:
            ok = crypt32.CryptProtectData(
                ctypes.byref(input_blob),
                self._DESCRIPTION,
                None,
                None,
                None,
                self._CRYPTPROTECT_UI_FORBIDDEN,
                ctypes.byref(output_blob),
            )
            if not ok:
                error_code = ctypes.get_last_error()
                raise OSError(error_code, "CryptProtectData failed.")
            return ctypes.string_at(output_blob.pbData, output_blob.cbData)
        finally:
            if input_blob.cbData:
                ctypes.memset(input_blob.pbData, 0, input_blob.cbData)
            self._free_local(output_blob.pbData)
            del input_buffer

    def unprotect(self, ciphertext: bytes) -> bytes:
        if os.name != "nt":
            raise LocalProtectionUnavailable("Windows DPAPI is unavailable.")
        DATA_BLOB, input_buffer, input_blob = self._data_blob(ciphertext)
        output_blob = DATA_BLOB()
        crypt32 = ctypes.WinDLL("Crypt32", use_last_error=True)
        crypt32.CryptUnprotectData.argtypes = [
            ctypes.POINTER(DATA_BLOB),
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            wintypes.DWORD,
            ctypes.POINTER(DATA_BLOB),
        ]
        crypt32.CryptUnprotectData.restype = wintypes.BOOL
        try:
            ok = crypt32.CryptUnprotectData(
                ctypes.byref(input_blob),
                None,
                None,
                None,
                None,
                self._CRYPTPROTECT_UI_FORBIDDEN,
                ctypes.byref(output_blob),
            )
            if not ok:
                error_code = ctypes.get_last_error()
                raise OSError(error_code, "CryptUnprotectData failed.")
            plaintext = ctypes.string_at(output_blob.pbData, output_blob.cbData)
            return plaintext
        finally:
            # The DPAPI-allocated output contains cleartext after unprotect.
            if output_blob.pbData and output_blob.cbData:
                ctypes.memset(output_blob.pbData, 0, output_blob.cbData)
            self._free_local(output_blob.pbData)
            del input_buffer


__all__ = ["LocalProtectionUnavailable", "WindowsDpapiProtector"]
