"""Tokenization and lexical helpers for Arabic text.

Whitespace tokenization is wrong for Arabic user text that mixes tashkeel,
punctuation, and Latin fragments.  These helpers give LUNA a small, fast,
dependency-free pipeline:

    raw text -> normalize -> tokenize -> filter stopwords -> (optional) stem

The stopword list covers the highest-frequency Arabic function words seen in
assistant conversations (Egyptian and MSA).  It is intentionally short; keep
it that way so skill matching does not lose signal.
"""

from __future__ import annotations

import re

from .normalize import normalize, strip_diacritics

__all__ = [
    "tokenize",
    "tokenize_normalized",
    "STOPWORDS",
    "filter_stopwords",
    "light_stem",
    "ngrams",
    "char_ngrams",
    "jaccard",
]

_TOKEN_RE = re.compile(
    r"[\u0621-\u064A\u0660-\u0669\u06F0-\u06F9a-zA-Z0-9_]+"
)

# Function words that almost never change intent.  Stored normalized/folded.
STOPWORDS: frozenset[str] = frozenset(
    """في من على الى إلى عن مع هذا هذه ذلك تلك اللي اللى الذي التي هو هي هم هن انا أنا
    انت أنت انتم احنا إحنا كان كانت يكون تكون قد لقد ثم فب فقط ايضا أيضا كذلك او أو
    ولا ولم لما لم لن ان أن إن اذا إذا لو كي حتى غير بس لكن لا نعم يا ال الهما
    الى عندي عندى عنده عندها عندنا عندهم كل بعض غير سوف ربما ممكن لازم يجب لا بد
    the a an of to in on at for with and or is are was were be been it its this that
    i you he she we they my your his her our their do does did have has had will
    would can could should may might must not no yes so as by from but if then than
    very just about into over under again once here there when why how all any both
    each few more most other some such only own same too s t don now"""
    .split()
)


def tokenize(text: str) -> list[str]:
    """Tokenize raw text into word-ish tokens (Arabic or Latin), keeping order.

    Diacritics are stripped so a single surface form maps to one token.
    Punctuation is treated as a separator.
    """
    if not text:
        return []
    cleaned = strip_diacritics(text)
    return _TOKEN_RE.findall(cleaned)


def tokenize_normalized(text: str, drop_stopwords: bool = False) -> list[str]:
    """Normalize (fold alef/yaa/taa) then tokenize, optionally dropping stopwords."""
    norm = normalize(text)
    toks = _TOKEN_RE.findall(norm)
    if drop_stopwords:
        toks = [t for t in toks if t not in STOPWORDS and t != "ال" ]
    return toks


def filter_stopwords(tokens: list[str]) -> list[str]:
    """Drop stopwords and bare definite articles from a token list."""
    return [t for t in tokens if t not in STOPWORDS and t not in {"ال", "و", "ف", "ب", "ل"}]


def light_stem(token: str) -> str:
    """Very light Arabic stem: strip the definite article and a few suffixes.

    Not a real stemmer and not meant to be one: it just improves recall for
    exact-key lookups ("الطعام" -> "طعام", "المشغلين" -> "مشغل").
    """
    t = token
    if t.startswith("ال") and len(t) > 4:
        t = t[2:]
    for suffix in ("ات", "ون", "ين", "ان", "ها", "هم", "كم", "نا"):
        if t.endswith(suffix) and len(t) - len(suffix) >= 3:
            t = t[: -len(suffix)]
            break
    return t


def ngrams(tokens: list[str], size: int = 2) -> list[tuple[str, ...]]:
    """Word n-grams; returns [] when fewer tokens than ``size``."""
    if size <= 0 or len(tokens) < size:
        return []
    return [tuple(tokens[i : i + size]) for i in range(len(tokens) - size + 1)]


def char_ngrams(text: str, size: int = 3) -> list[str]:
    """Character n-grams over the normalized text, for fuzzy matching keys."""
    norm = normalize(text).replace(" ", "")
    if len(norm) < size:
        return [norm] if norm else []
    return [norm[i : i + size] for i in range(len(norm) - size + 1)]


def jaccard(a: list[str], b: list[str]) -> float:
    """Jaccard similarity between two token lists (order-free)."""
    sa, sb = set(a), set(b)
    if not sa and not sb:
        return 0.0
    union = sa | sb
    if not union:
        return 0.0
    return len(sa & sb) / len(union)
