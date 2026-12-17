"""luna_word_break — تقسيم الكلمات.

هل تنقسم السلسلة إلى كلمات معجمية؟ مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def word_break(text, dictionary):
        "هل تُقسم السلسلة كاملة إلى كلمات من المعجم؟"
        text = str(text)
        words = set(str(w) for w in dictionary)
        size = len(text)
        reachable = [False] * (size + 1)
        reachable[0] = True
        for end in range(1, size + 1):
                for start in range(end):
                        if reachable[start] and text[start:end] in words:
                                reachable[end] = True
                                break
        return reachable[size]


def word_break_all(text, dictionary, limit=100):
        "كل طرق التقسيم الممكنة."
        text = str(text)
        words = set(str(w) for w in dictionary)
        size = len(text)
        results = []

        def walk(start, parts):
                if len(results) >= limit:
                        return
                if start == size:
                        results.append(" ".join(parts))
                        return
                for end in range(start + 1, size + 1):
                        piece = text[start:end]
                        if piece in words:
                                parts.append(piece)
                                walk(end, parts)
                                parts.pop()

        walk(0, [])
        return results


def min_words_split(text, dictionary):
        "أقل عدد كلمات للتقسيم، أو -1."
        text = str(text)
        words = set(str(w) for w in dictionary)
        size = len(text)
        best = [0] + [float("inf")] * size
        for end in range(1, size + 1):
                for start in range(end):
                        if best[start] != float("inf") and text[start:end] in words:
                                best[end] = min(best[end], best[start] + 1)
        return best[size] if best[size] != float("inf") else -1


def max_coverage(text, dictionary):
        "أطول بادئة قابلة للتقسيم بالكامل."
        text = str(text)
        words = set(str(w) for w in dictionary)
        size = len(text)
        reachable = [False] * (size + 1)
        reachable[0] = True
        last = 0
        for end in range(1, size + 1):
                for start in range(end):
                        if reachable[start] and text[start:end] in words:
                                reachable[end] = True
                                last = max(last, end)
                                break
        return last


__all__ = [
        "word_break", "word_break_all",
        "min_words_split", "max_coverage",
]
