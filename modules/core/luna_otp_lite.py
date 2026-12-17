"""luna_otp_lite — كلمات مرور صالحة لمرة واحدة (HOTP/TOTP).

توليد HMAC-SHA1 قياسي مع تشفير Base32. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import base64 as _base64
import hashlib as _hashlib
import hmac as _hmac
import struct as _struct
import time as _time


def _dynamic_truncate(digest, digits):
    offset = digest[-1] & 0x0F
    code = _struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return code % (10 ** digits)


def normalize_secret(secret):
    "يطبّق سرًا نصيًا إلى Base32 قياسي."
    data = str(secret or "").strip().replace(" ", "").upper()
    if not data:
        raise ValueError("empty secret")
    padding = "=" * ((8 - len(data) % 8) % 8)
    try:
        return _base64.b32decode(data + padding)
    except Exception:
        cleaned = data + padding
        raise ValueError("secret is not valid base32")


def hotp(secret, counter, digits=6, algorithm="sha1"):
    "كلمة مرور لمرة واحدة قائمة على العداد."
    if digits < 6 or digits > 8:
        raise ValueError("digits must be 6..8")
    key = normalize_secret(secret)
    if algorithm != "sha1":
        raise ValueError("only sha1 supported")
    digest = _hmac.new(key, _struct.pack(">Q", int(counter)), _hashlib.sha1).digest()
    code = _dynamic_truncate(digest, digits)
    return str(code).zfill(digits)


def totp(secret, now=None, step=30, digits=6, t0=0):
    "كلمة مرور مؤقتة (TOTP)."
    if step <= 0:
        raise ValueError("step must be positive")
    if now is None:
        now = _time.time()
    counter = int((float(now) - t0) // step)
    return hotp(secret, counter, digits=digits)


def verify(secret, code, counter, digits=6, window=1):
    "يتحقق من رمز HOTP مع نافذة عدادات."
    code = str(code or "").strip()
    for offset in range(0, max(int(window), 0) + 1):
        if hotp(secret, counter + offset, digits=digits) == code:
            return counter + offset
    return None


def verify_totp(secret, code, now=None, step=30, digits=6, window=1):
    "يتحقق من TOTP مع نافذة زمنية."
    if now is None:
        now = _time.time()
    if step <= 0:
        raise ValueError("step must be positive")
    counter = int((float(now) - 0) // step)
    return verify(secret, code, counter - int(window), digits=digits, window=int(window) * 2 + 1) is not None


def provisioning_uri(secret, account, issuer="LUNA", digits=6, period=30):
    "رابط otpauth:// للإضافة للتطبيقات."
    account = str(account or "user")
    issuer = str(issuer or "LUNA")
    return ("otpauth://totp/" + issuer + ":" + account
            + "?secret=" + str(secret).replace(" ", "").upper()
            + "&issuer=" + issuer + "&digits=" + str(digits) + "&period=" + str(period))


def steam_style(secret, counter, groups=5):
    "تنسيق رمز بمجموعات مقروءة."
    code = hotp(secret, counter, digits=groups * 2)
    return " ".join(code[i:i + 2] for i in range(0, len(code), 2))


__all__ = [
    "hotp", "totp", "verify", "verify_totp", "normalize_secret",
    "provisioning_uri", "steam_style",
]
