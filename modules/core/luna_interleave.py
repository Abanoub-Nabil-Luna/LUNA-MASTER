"""luna_interleave — دمج وتشابك تسلسلات.

تداخل عناصر ودمج مرتب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def interleave(*sequences):
    "يتناوب بين تسلسلات حتى نفادها."
    out = []
    pools = [list(seq) for seq in sequences]
    active = [pool for pool in pools if pool]
    index = 0
    while active:
        current = active[index % len(active)]
        out.append(current.pop(0))
        if not current:
            active.remove(current)
            index = 0
        else:
            index += 1
    return out


def interleave_fixed(sequences, fill=None):
    "تناوب بطول موحد مع حشو."
    sequences = [list(seq) for seq in sequences]
    if not sequences:
        return []
    max_length = max(len(seq) for seq in sequences)
    out = []
    for position in range(max_length):
        for seq in sequences:
            if position < len(seq):
                out.append(seq[position])
            else:
                out.append(fill)
    return out


def merge_sorted(a, b):
    "يدمج قائمتين مرتبتين."
    a = list(a)
    b = list(b)
    out = []
    i = j = 0
    while i < len(a) and j < len(b):
        if a[i] <= b[j]:
            out.append(a[i])
            i += 1
        else:
            out.append(b[j])
            j += 1
    out.extend(a[i:])
    out.extend(b[j:])
    return out


def zip_exact(*sequences):
    "أزواج بطول أقصر قائمة."
    if not sequences:
        return []
    size = min(len(seq) for seq in sequences)
    return [tuple(seq[i] for seq in sequences) for i in range(size)]


def alternate_case(text):
    "يتناوب بين صغير وكبير لللاتينية."
    out = []
    toggle = True
    for ch in str(text or ""):
        if ch.isalpha():
            out.append(ch.upper() if toggle else ch.lower())
            toggle = not toggle
        else:
            out.append(ch)
    return "".join(out)


def weave_lists(a, b, ratio=(2, 1)):
    "يأخذ k من a ثم m من b بالتناوب."
    take_a, take_b = ratio
    take_a = int(take_a)
    take_b = int(take_b)
    if take_a <= 0 or take_b <= 0:
        raise ValueError("ratio parts must be positive")
    a = list(a)
    b = list(b)
    out = []
    while a or b:
        for _ in range(take_a):
            if a:
                out.append(a.pop(0))
        for _ in range(take_b):
            if b:
                out.append(b.pop(0))
    return out


def balanced_interleave(a, b):
    "تناوب واحد لواحد مع بقاء الفائض بالنهاية."
    out = []
    for first, second in zip(list(a), list(b)):
        out.append(first)
        out.append(second)
    a_rest = list(a)
    b_rest = list(b)
    size = min(len(a_rest), len(b_rest))
    rest = a_rest[size:] + b_rest[size:]
    return out + rest


__all__ = [
    "interleave", "interleave_fixed", "merge_sorted", "zip_exact",
    "alternate_case", "weave_lists", "balanced_interleave",
]
