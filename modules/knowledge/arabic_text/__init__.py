"""Arabic text utilities for LUNA/VEIO.

Pure-Python helpers used at runtime to normalize, tokenize, and parse Arabic
user text.  No third-party dependencies; safe to import from any entry point
(desktop app, control tower, CLI, or evals).

Submodules
----------
normalize
    Orthographic normalization (hamza forms, alef variants, taa marbuta,
    diacritics, tatweel, punctuation).
numerals
    Arabic-Indic <-> Western digit conversion and Arabic number-word parsing.
tokens
    Tokenization, stopword filtering, and lightweight stemming.
parser
    Intent-ish extraction helpers: numbers, dates, quoted phrases, commands.
"""

from . import normalize, numerals, parser, tokens

__all__ = ["normalize", "numerals", "parser", "tokens"]
