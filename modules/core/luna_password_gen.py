"""luna_password_gen — توليد كلمات مرور قوية وتقييم قوتها.

مجموعات محارف، ضمانات فئات، وعبارات مرور. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import secrets as _secrets
import string as _string

LOWER = _string.ascii_lowercase
UPPER = _string.ascii_uppercase
DIGITS = _string.digits
SYMBOLS = "!@#$%^&*()-_=+[]{};:,.<>?"


def generate(length=16, use_upper=True, use_digits=True, use_symbols=True,
             exclude_ambiguous=False):
    "يولد كلمة مرور تضمن فئة واحدة على الأقل من كل فئة مطلوبة."
    length = int(length)
    if length < 4:
        raise ValueError("length must be >= 4")
    pools = [LOWER]
    if use_upper:
        pools.append(UPPER)
    if use_digits:
        pools.append(DIGITS)
    if use_symbols:
        pools.append(SYMBOLS)
    if exclude_ambiguous:
        ambiguous = set("O0oIl1|")
        pools = ["".join(ch for ch in pool if ch not in ambiguous) for pool in pools]
    if any(not pool for pool in pools):
        raise ValueError("empty character pool")
    all_chars = "".join(pools)
    if length < len(pools):
        raise ValueError("length shorter than required classes")
    password_chars = [_secrets.choice(pool) for pool in pools]
    password_chars += [_secrets.choice(all_chars) for _ in range(length - len(pools))]
    _secrets.SystemRandom().shuffle(password_chars)
    return "".join(password_chars)


def passphrase(words_count=4, separator="-", wordlist=None):
    "عبارة مرور من قائمة كلمات."
    words_count = int(words_count)
    if words_count < 2:
        raise ValueError("words_count must be >= 2")
    words = wordlist or ["قمرة", "نجمة", "بحر", "جبل", "نهر", "رمل", "طير",
                         "شمس", "قمر", "سحاب", "مطر", "ورد", "نخيل", "صقر"]
    picked = [_secrets.choice(words) for _ in range(words_count)]
    return separator.join(picked)


def strength(password):
    "تقييم قوة من 0 إلى 4."
    data = str(password or "")
    if not data:
        return 0
    score = 0
    if len(data) >= 8:
        score += 1
    if len(data) >= 12:
        score += 1
    variety = sum([
        any(c.islower() for c in data),
        any(c.isupper() for c in data),
        any(c.isdigit() for c in data),
        any(not c.isalnum() for c in data),
    ])
    score += 1 if variety >= 3 else 0
    score += 1 if variety == 4 and len(data) >= 12 else 0
    return min(score, 4)


def strength_label(password):
    "وسم عربي للقوة."
    labels = ["ضعيفة جدًا", "ضعيفة", "متوسطة", "قوية", "قوية جدًا"]
    return labels[strength(password)]


def entropy_bits(password):
    "تقدير إنتروبيا بالبت."
    data = str(password or "")
    if not data:
        return 0.0
    pool = 0
    if any(c.islower() for c in data):
        pool += 26
    if any(c.isupper() for c in data):
        pool += 26
    if any(c.isdigit() for c in data):
        pool += 10
    if any(not c.isalnum() for c in data):
        pool += 32
    if pool == 0:
        return 0.0
    import math as _math
    return round(len(data) * _math.log2(pool), 1)


def has_common_pattern(password, commons=None):
    "هل تحتوي كلمة مرور على أنماط شائعة؟"
    data = str(password or "").lower()
    commons = commons or ["123456", "password", "qwerty", "abc123", "111111", "aaaa"]
    return any(c in data for c in commons)


def generate_pin(length=6):
    "رمز رقمي فقط."
    length = int(length)
    if length < 4 or length > 12:
        raise ValueError("length must be 4..12")
    return "".join(_secrets.choice(DIGITS) for _ in range(length))


def batch_generate(count, **kwargs):
    "يدفع كلمات مرور متعددة فريدة."
    count = int(count)
    if count < 1:
        raise ValueError("count must be >= 1")
    out = set()
    guard = 0
    while len(out) < count and guard < count * 50:
        out.add(generate(**kwargs))
        guard += 1
    if len(out) < count:
        raise ValueError("could not generate enough unique passwords")
    return sorted(out)


__all__ = [
    "LOWER", "UPPER", "DIGITS", "SYMBOLS", "generate", "passphrase",
    "strength", "strength_label", "entropy_bits", "has_common_pattern",
    "generate_pin", "batch_generate",
]
