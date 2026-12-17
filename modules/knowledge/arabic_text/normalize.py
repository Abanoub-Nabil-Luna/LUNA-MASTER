"""Orthographic normalization for Arabic text.

Arabic user input arrives with many equivalent spellings of the same word:
alef variants (ا / أ / إ / آ), yaa variants (ي / ى), taa marbuta (ة / ه),
hamza carriers (ؤ / ئ), diacritics (tashkeel), and the tatweel elongation
character used for decorative stretching.

LUNA normalizes before doing anything else (matching skills, memory lookups,
deduplication, eval scoring) because comparing raw surface forms makes the
assistant miss obvious matches.

The canonical form produced here is *not* for display; it is an internal key
form.  Keep the original text around whenever the answer will be shown.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

__all__ = [
    "NormalizationProfile",
    "DEFAULT_PROFILE",
    "normalize",
    "normalize_light",
    "strip_diacritics",
    "strip_tatweel",
    "fold_alef",
    "fold_yaa",
    "fold_taa_marbuta",
    "unify_hamza",
    "collapse_whitespace",
    "remove_punctuation",
    "ArabicNormalizer",
]

# Tashkeel: fatha, damma, kasra, sukun, shadda, plus the Quranic marks.
_TASHKEEL = re.compile(r"[\u064B-\u065F\u0670\u06D6-\u06ED]")
_TATWEEL = re.compile(r"\u0640+")
_ARABIC_PUNCT = "،؛؟«»…"
_ASCII_PUNCT = re.compile(r"[!\"#$%&'()*+,\-./:;<=>?@\[\\\]^_`{|}~]")
_MULTISPACE = re.compile(r"\s+")


@dataclass(frozen=True)
class NormalizationProfile:
    """Which folds to apply, in a fixed, documented order.

    The order matters: diacritics are removed first so that hamza carriers
    lose their marks before folding, and whitespace collapsing runs last so
    removals never leave double spaces.
    """

    strip_marks: bool = True
    strip_tatweel: bool = True
    fold_alef: bool = True
    fold_yaa: bool = True
    fold_taa: bool = True
    unify_hamza: bool = False
    drop_punct: bool = False
    lowercase_latin: bool = True

    def describe(self) -> str:  # pragma: no cover - trivial
        flags = [name for name in self.__dict__ if getattr(self, name)]
        return ",".join(sorted(flags))


DEFAULT_PROFILE = NormalizationProfile()

# Character maps -----------------------------------------------------------

_ALEF_MAP = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا"})
_YAA_MAP = str.maketrans({"ى": "ي", "ﻯ": "ي"})
_TAA_MAP = str.maketrans({"ة": "ه"})
_HAMZA_MAP = str.maketrans({"ؤ": "و", "ئ": "ي", "ء": ""})

_ARABIC_INDIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
_EXTENDED_ARABIC_INDIC = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")


def strip_diacritics(text: str) -> str:
    """Remove tashkeel and Quranic annotation marks."""
    return _TASHKEEL.sub("", text)


def strip_tatweel(text: str) -> str:
    """Remove kashida/tatweel elongation characters."""
    return _TATWEEL.sub("", text)


def fold_alef(text: str) -> str:
    """Fold alef variants (أ إ آ ٱ) to bare alef (ا)."""
    return text.translate(_ALEF_MAP)


def fold_yaa(text: str) -> str:
    """Fold alef maqsura (ى) to yaa (ي)."""
    return text.translate(_YAA_MAP)


def fold_taa_marbuta(text: str) -> str:
    """Fold taa marbuta (ة) to haa (ه)."""
    return text.translate(_TAA_MAP)


def unify_hamza(text: str) -> str:
    """Aggressively drop hamza carriers.

    Off by default: ؤ/ئ carry real information in careful writing.  Enable
    only for fuzzy search keys, never for stored originals.
    """
    return text.translate(_HAMZA_MAP)


def to_western_digits(text: str) -> str:
    """Convert Arabic-Indic and Extended Arabic-Indic digits to ASCII digits."""
    return text.translate(_ARABIC_INDIC_DIGITS).translate(_EXTENDED_ARABIC_INDIC)


def remove_punctuation(text: str, keep_arabic: bool = True) -> str:
    """Remove punctuation; Arabic punctuation is kept unless asked otherwise."""
    out = _ASCII_PUNCT.sub(" ", text)
    if not keep_arabic:
        out = out.translate(str.maketrans("", "", _ARABIC_PUNCT))
    return out


def collapse_whitespace(text: str) -> str:
    """Trim and collapse all whitespace runs to single spaces."""
    return _MULTISPACE.sub(" ", text).strip()


@dataclass
class ArabicNormalizer:
    """Stateful normalizer holding a profile, for pipelines that normalize
    thousands of strings with the same settings."""

    profile: NormalizationProfile = field(default_factory=NormalizationProfile)
    cache: dict = field(default_factory=dict)

    def normalize(self, text: str) -> str:
        cached = self.cache.get(text)
        if cached is not None:
            return cached
        result = normalize(text, self.profile)
        if len(self.cache) < 4096:
            self.cache[text] = result
        return result


def normalize(text: str, profile: NormalizationProfile | None = None) -> str:
    """Normalize Arabic (or mixed Arabic/Latin) text into a key form.

    Steps, in fixed order:
      1. NFKC unicode normalization.
      2. digit conversion (Arabic-Indic -> ASCII).
      3. diacritic removal (optional, default on).
      4. tatweel removal (optional, default on).
      5. alef / yaa / taa-marbuta folding (optional, defaults on).
      6. hamza unification (optional, default off).
      7. punctuation removal (optional, default off).
      8. Latin lowercasing (optional, default on).
      9. whitespace collapsing (always).
    """
    if not text:
        return ""
    p = profile or DEFAULT_PROFILE

    import unicodedata

    out = unicodedata.normalize("NFKC", text)
    out = to_western_digits(out)
    if p.strip_marks:
        out = strip_diacritics(out)
    if p.strip_tatweel:
        out = strip_tatweel(out)
    if p.fold_alef:
        out = fold_alef(out)
    if p.fold_yaa:
        out = fold_yaa(out)
    if p.fold_taa:
        out = fold_taa_marbuta(out)
    if p.unify_hamza:
        out = unify_hamza(out)
    if p.drop_punct:
        out = remove_punctuation(out, keep_arabic=False)
    if p.lowercase_latin:
        out = out.lower()
    return collapse_whitespace(out)


def normalize_light(text: str) -> str:
    """Display-safe normalization: only whitespace, digits, and tatweel.

    Use for user-visible echoes where spelling must be preserved but visual
    noise should go.
    """
    if not text:
        return ""
    return collapse_whitespace(to_western_digits(strip_tatweel(text)))
