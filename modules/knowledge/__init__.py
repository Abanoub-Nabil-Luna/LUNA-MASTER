"""LUNA knowledge layer.

Language-aware utilities that the assistant runtime uses to understand and
normalize user text before it reaches skills, memory, or evals.

The first subpackage, ``arabic_text``, covers the Arabic text processing that
VEIO/LUNA needs at runtime: normalization, diacritic handling, numeral
conversion, tokenization, and lightweight parsing helpers.

Everything here is dependency-free and pure Python so the desktop app can
import it without optional requirements installed.
"""

from modules.knowledge.arabic_text import (
    normalize,
    numerals,
    parser,
    tokens,
)

__all__ = ["normalize", "numerals", "parser", "tokens"]
