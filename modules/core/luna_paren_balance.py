"""luna_paren_balance — توازن الأقواس.

فحص وتصحيح. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

PAIRS = {")": "(", "]": "[", "}": "{", ">": "<"}
OPENS = set(PAIRS.values())


def balance_status(text):
    "حالة التوازن مع موضع أول خلل."
    stack = []
    for index, char in enumerate(str(text)):
        if char in OPENS:
            stack.append((char, index))
        elif char in PAIRS:
            if not stack or stack[-1][0] != PAIRS[char]:
                return {"balanced": False, "error_index": index, "error_char": char}
            stack.pop()
    if stack:
        return {"balanced": False, "error_index": stack[-1][1], "error_char": stack[-1][0]}
    return {"balanced": True, "error_index": None, "error_char": None}


def is_balanced(text):
    "هل النص متوازن؟"
    return balance_status(text)["balanced"]


def max_depth(text):
    "أقصى عمق تداخل."
    depth = 0
    best = 0
    for char in str(text):
        if char in OPENS:
            depth += 1
            best = max(best, depth)
        elif char in PAIRS.values():
            depth -= 1
            if depth < 0:
                raise ValueError("unbalanced text")
    if depth != 0:
        raise ValueError("unbalanced text")
    return best


def autoclose(text):
    "يغلق الأقواس المفتوحة في النهاية."
    stack = []
    for char in str(text):
        if char in OPENS:
            stack.append(char)
        elif char in PAIRS and stack and stack[-1] == PAIRS[char]:
            stack.pop()
    closers = {v: k for k, v in PAIRS.items()}
    return str(text) + "".join(closers[c] for c in reversed(stack))


def remove_unbalanced(text):
    "يحذف الأقواس غير المتوازنة."
    status = balance_status(text)
    if status["balanced"]:
        return str(text)
    keep = []
    stack = []
    bad = set()
    for index, char in enumerate(str(text)):
        if char in OPENS:
            stack.append((char, index))
        elif char in PAIRS:
            if stack and stack[-1][0] == PAIRS[char]:
                stack.pop()
            else:
                bad.add(index)
    bad.update(index for _, index in stack)
    for index, char in enumerate(str(text)):
        if index not in bad:
            keep.append(char)
    return "".join(keep)


def count_pairs(text):
    "عدد الأزواج المتطابقة."
    count = 0
    stack = []
    for char in str(text):
        if char in OPENS:
            stack.append(char)
        elif char in PAIRS and stack and stack[-1] == PAIRS[char]:
            stack.pop()
            count += 1
    return count


__all__ = [
    "balance_status", "is_balanced", "max_depth", "autoclose",
    "remove_unbalanced", "count_pairs",
]
