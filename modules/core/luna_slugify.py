"""luna_slugify — روابط ودّية (slugs) من نصوص عربية وإنجليزية.

قواعد تنظيف مرنة مع حدود طول وترقيم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

_MAP = {
    "أ": "a", "إ": "e", "آ": "a", "ا": "a", "ب": "b", "ت": "t", "ث": "th",
    "ج": "j", "ح": "h", "خ": "kh", "د": "d", "ذ": "dh", "ر": "r", "ز": "z",
    "س": "s", "ش": "sh", "ص": "s", "ض": "d", "ط": "t", "ظ": "z", "ع": "a",
    "غ": "gh", "ف": "f", "ق": "q", "ك": "k", "ل": "l", "م": "m", "ن": "n",
    "ه": "h", "و": "w", "ي": "y", "ى": "a", "ة": "h", "ء": "",
}


def transliterate_arabic(text):
    "يحول حروفًا عربية إلى لاتينية تقريبية."
    out = []
    for ch in str(text or ""):
        if ch in _MAP:
            out.append(_MAP[ch])
        else:
            out.append(ch)
    return "".join(out)


def slugify(text, separator="-", lowercase=True, max_length=None):
    "يصنع slug من نص."
    separator = str(separator or "-")
    if not separator:
        raise ValueError("separator cannot be empty")
    data = transliterate_arabic(str(text or ""))
    if lowercase:
        data = data.lower()
    data = _re.sub(r"[^\w\s-]", "", data)
    data = _re.sub(r"[\s_-]+", separator, data.strip())
    data = data.strip(separator)
    if max_length is not None:
        max_length = int(max_length)
        if max_length < 1:
            raise ValueError("max_length must be >= 1")
        if len(data) > max_length:
            data = data[:max_length].rstrip(separator)
    return data


def slugify_unique(text, existing, separator="-"):
    "slug فريد بترقيم لاحق."
    base = slugify(text, separator=separator) or "item"
    taken = {str(e) for e in existing}
    if base not in taken:
        return base
    counter = 2
    while base + separator + str(counter) in taken:
        counter += 1
    return base + separator + str(counter)


def batch_slugs(titles, separator="-"):
    "slugs فريدة لقائمة عناوين."
    used = []
    out = []
    for title in titles:
        slug = slugify_unique(title, used, separator)
        used.append(slug)
        out.append(slug)
    return out


def validate_slug(slug, max_length=80):
    "هل النص slug صالح؟"
    data = str(slug or "")
    if not data or len(data) > int(max_length):
        return False
    if data.startswith("-") or data.endswith("-"):
        return False
    return _re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", data) is not None


def denormalize(slug, separator="-"):
    "يحوّل slug لكلمات."
    return [p for p in str(slug or "").split(separator) if p]


def camel_to_slug(identifier, separator="-"):
    "من camelCase إلى slug."
    data = _re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", str(identifier or ""))
    return slugify(data, separator=separator)


__all__ = [
    "transliterate_arabic", "slugify", "slugify_unique", "batch_slugs",
    "validate_slug", "denormalize", "camel_to_slug",
]
