"""luna_letter_combinations — تركيبات حرفية.

توليد تركيبات من مفاتيح. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from itertools import product as _product


def letter_combinations(digits, mapping=None):
        "كل تركيبات الأحرف لأرقام."
        default = {
                "2": "abc", "3": "def", "4": "ghi", "5": "jkl",
                "6": "mno", "7": "pqrs", "8": "tuv", "9": "wxyz",
        }
        table = mapping if mapping is not None else default
        digits = str(digits)
        if any(d not in table for d in digits):
                raise ValueError("unsupported digit")
        if not digits:
                return []
        options = [table[d] for d in digits]
        return ["".join(combo) for combo in _product(*options)]


def combinations_count(digits, mapping=None):
        "عدد التركيبات بلا توليدها."
        default = {
                "2": "abc", "3": "def", "4": "ghi", "5": "jkl",
                "6": "mno", "7": "pqrs", "8": "tuv", "9": "wxyz",
        }
        table = mapping if mapping is not None else default
        digits = str(digits)
        if not digits:
                return 0
        count = 1
        for d in digits:
                if d not in table:
                        raise ValueError("unsupported digit")
                count *= len(table[d])
        return count


def keypad_sum(digits):
        "مجموع عدد الحروف لمفاتيح."
        default = {
                "2": "abc", "3": "def", "4": "ghi", "5": "jkl",
                "6": "mno", "7": "pqrs", "8": "tuv", "9": "wxyz",
        }
        digits = str(digits)
        return sum(len(default[d]) for d in digits if d in default)


def combinations_by_prefix(digits, prefix, mapping=None):
        "تركيبات تبدأ ببادئة."
        return [c for c in letter_combinations(digits, mapping) if c.startswith(prefix)]


__all__ = [
        "letter_combinations", "combinations_count",
        "keypad_sum", "combinations_by_prefix",
]
