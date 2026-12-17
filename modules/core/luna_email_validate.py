"""luna_email_validate — تحقق بريد إلكتروني عملي بلا مكتبات خارجية.

قواعد واقعية: بنية، محارف ممنوعة، طول، نطاق، واقتراحات مطابقة.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

_LOCAL_CHARS = "A-Za-z0-9!#$%&'*+/=?^_" + chr(96) + "{|}~.-"
_LOCAL_RE = _re.compile("^[" + _LOCAL_CHARS + "]+$")
_DOMAIN_RE = _re.compile(r"^[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?(\.[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?)+$")
_COMMON_DOMAINS = ["gmail.com", "yahoo.com", "hotmail.com", "outlook.com",
                   "icloud.com", "aol.com", "proton.me", "live.com"]


def split_address(text):
    "يقسم بريدًا إلى (محلي، نطاق) أو يرفع للصيغ المستحيلة."
    data = str(text or "").strip()
    if "@" not in data:
        raise ValueError("missing @: " + data)
    local, _, domain = data.rpartition("@")
    if not local or not domain:
        raise ValueError("empty local or domain part")
    return local, domain


def is_valid(text):
    "تحقق عملي شامل."
    try:
        local, domain = split_address(text)
    except ValueError:
        return False
    if len(text) > 254 or len(local) > 64:
        return False
    if local.startswith(".") or local.endswith(".") or ".." in local:
        return False
    if not _LOCAL_RE.match(local):
        return False
    if len(domain) > 253:
        return False
    if not _DOMAIN_RE.match(domain):
        return False
    tld = domain.rsplit(".", 1)[-1]
    if not tld.isalpha() or len(tld) < 2:
        return False
    return True


def local_part(text):
    "يرجع الجزء المحلي أو None."
    try:
        return split_address(text)[0]
    except ValueError:
        return None


def domain_part(text):
    "يرجع النطاق أو None."
    try:
        return split_address(text)[1].lower()
    except ValueError:
        return None


def canonical(text):
    "كانونيكال جيميل: إزالة النقاط و+tag في الجزء المحلي."
    try:
        local, domain = split_address(text)
    except ValueError:
        return ""
    domain = domain.lower()
    if domain in ("gmail.com", "googlemail.com"):
        base = local.split("+", 1)[0].replace(".", "").lower()
        return base + "@gmail.com"
    return local.lower() + "@" + domain


def same_mailbox(a, b):
    "هل عنوانان يمثلان نفس الصندوق (كانونيكال جيميل)؟"
    ca, cb = canonical(a), canonical(b)
    return bool(ca) and ca == cb


def suggestions(text, known_domains=None):
    "يقترح تصحيح نطاقات شائعة المكتوبة خطأ."
    known = known_domains or _COMMON_DOMAINS
    try:
        _local, domain = split_address(text)
    except ValueError:
        return []
    domain = domain.lower()
    if domain in known:
        return []
    out = []
    for cand in known:
        score = _domain_similarity(domain, cand)
        if score >= 0.8:
            out.append((cand, score))
    out.sort(key=lambda p: (-p[1], p[0]))
    return [d for d, _s in out[:3]]


def _domain_similarity(a, b):
    a, b = a.lower(), b.lower()
    if not a or not b:
        return 0.0
    m = min(len(a), len(b))
    same = sum(1 for x, y in zip(a, b) if x == y)
    return same / max(len(a), len(b)) * (2 * m / (len(a) + len(b)))


def extract_emails(text):
    "يستخرج البريدات المرشحة من نص."
    pattern = _re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
    found = pattern.findall(str(text or ""))
    return [f for f in found if is_valid(f)]


def mask_email(text, keep_local_chars=2):
    "إخفاء بريد للعرض."
    try:
        local, domain = split_address(text)
    except ValueError:
        return ""
    keep = max(1, int(keep_local_chars))
    shown = local[:keep]
    return shown + "***@" + domain


__all__ = [
    "split_address", "is_valid", "local_part", "domain_part", "canonical",
    "same_mailbox", "suggestions", "extract_emails", "mask_email",
]
