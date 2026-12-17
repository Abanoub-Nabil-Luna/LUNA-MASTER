"""luna_tokenizer_lite — قطع نصوص إلى رموز بأنماط قابلة للضبط.

كلمات، جمل، رموز برمجية، وتوكنز بحثية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re


def words(text, keep_numbers=True):
    "كلمات نص بسيطة."
    pattern = r"[\w]+" if keep_numbers else r"[A-Za-z\u0600-\u06FF]+"
    return _re.findall(pattern, str(text or ""))


def sentences(text):
    "جمل تقريبية على نقاط وعلامات."
    data = str(text or "").strip()
    if not data:
        return []
    parts = _re.split(r"(?<=[.!؟?])\s+", data)
    return [p.strip() for p in parts if p.strip()]


def code_tokens(text):
    "رموز برمجية: معرفات، أرقام، معاملات."
    pattern = _re.compile(r"[A-Za-z_]\w*|\d+\.\d+|\d+|[^\w\s]")
    return pattern.findall(str(text or ""))


def search_terms(text, min_length=2, lowercase=True):
    "توكنز بحثية بحد أدنى للطول."
    min_length = int(min_length)
    if min_length < 1:
        raise ValueError("min_length must be >= 1")
    got = words(text)
    out = []
    for w in got:
        term = w.lower() if lowercase else w
        if len(term) >= min_length:
            out.append(term)
    return out


def n_grams_from_tokens(tokens, n):
    "مجموعات n من قائمة رموز."
    n = int(n)
    if n < 1:
        raise ValueError("n must be >= 1")
    tokens = list(tokens)
    return [tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1)]


def char_grams(text, n):
    "مجموعات حروف من نص."
    n = int(n)
    if n < 1:
        raise ValueError("n must be >= 1")
    data = str(text or "")
    return [data[i:i + n] for i in range(len(data) - n + 1)]


def camel_split(identifier):
    "يفكك معرف camelCase."
    data = str(identifier or "")
    if not data:
        return []
    parts = _re.findall(r"[A-Z]+(?![a-z])|[A-Z][a-z]*|[a-z]+|\d+", data)
    return [p.lower() for p in parts]


def snake_split(identifier):
    "يفكك معرف snake_case."
    return [p for p in str(identifier or "").split("_") if p]


def kebab_split(identifier):
    "يفكك معرف kebab-case."
    return [p for p in str(identifier or "").split("-") if p]


def to_camel(parts):
    "يبني camelCase من أجزاء."
    if not parts:
        return ""
    first = str(parts[0]).lower()
    rest = [str(p).capitalize() for p in parts[1:]]
    return first + "".join(rest)


def to_snake(parts):
    "يبني snake_case من أجزاء."
    return "_".join(str(p).lower() for p in parts if p)


def count_tokens(text):
    "عدد الكلمات."
    return len(words(text))


def types(tokens):
    "تصنيف الرموز: word/number/punct."
    out = []
    for token in tokens:
        if _re.fullmatch(r"\d+(\.\d+)?", token):
            out.append("number")
        elif _re.fullmatch(r"[A-Za-z_\u0600-\u06FF]\w*", token):
            out.append("word")
        else:
            out.append("punct")
    return out


__all__ = [
    "words", "sentences", "code_tokens", "search_terms",
    "n_grams_from_tokens", "char_grams", "camel_split", "snake_split",
    "kebab_split", "to_camel", "to_snake", "count_tokens", "types",
]
