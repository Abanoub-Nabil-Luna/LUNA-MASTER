"""luna_bracket_balance — توازن الأقواس.

فحص وتوليد وتصحيح الأقواس. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


PAIRS = {")": "(", "]": "[", "}": "{"}


def is_balanced(text):
        "هل الأقواس متوازنة ومتداخلة صحيحًا؟"
        text = str(text)
        stack = []
        for char in text:
                if char in "([{":
                        stack.append(char)
                elif char in PAIRS:
                        if not stack or stack.pop() != PAIRS[char]:
                                return False
        return not stack


def balance_position(text):
        "أول موضع خلل، أو -1 إن كان متوازنًا."
        text = str(text)
        stack = []
        for index, char in enumerate(text):
                if char in "([{":
                        stack.append(char)
                elif char in PAIRS:
                        if not stack or stack.pop() != PAIRS[char]:
                                return index
        return -1 if not stack else len(text)


def min_add_to_balance(text):
        "أقل عدد أقواس لإضافة."
        text = str(text)
        open_needed = 0
        close_needed = 0
        for char in text:
                if char == "(":
                        open_needed += 1
                elif char == ")":
                        if open_needed:
                                open_needed -= 1
                        else:
                                close_needed += 1
        return open_needed + close_needed


def generate_balanced(pairs, limit=200):
        "كل نصوص الأقواس الصحيحة بعدد أزواج."
        pairs = int(pairs)
        if pairs < 0:
                raise ValueError("pairs must be non-negative")
        out = []

        def build(open_count, close_count, current):
                if len(out) >= limit:
                        return
                if open_count == 0 and close_count == 0:
                        out.append(current)
                        return
                if open_count > 0:
                        build(open_count - 1, close_count, current + "(")
                if close_count > open_count:
                        build(open_count, close_count - 1, current + ")")

        build(pairs, pairs, "")
        return out


def longest_balanced_prefix(text):
        "أطول بادئة متوازنة للأقواس الدائرية."
        text = str(text)
        depth = 0
        best = 0
        for index, char in enumerate(text):
                if char == "(":
                        depth += 1
                elif char == ")":
                        if depth == 0:
                                break
                        depth -= 1
                        if depth == 0:
                                best = index + 1
        return text[:best]


__all__ = [
        "is_balanced", "balance_position", "min_add_to_balance",
        "generate_balanced", "longest_balanced_prefix",
]
