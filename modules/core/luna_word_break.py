"""luna_word_break — تقطيع الكلمات.

هل يمكن تقسيم السلسلة لكلمات القاموس؟ مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def word_break(text, dictionary):
        "هل يمكن تقطيع النص لكلمات من القاموس؟"
        text = str(text)
        words = set(str(word) for word in dictionary)
        n = len(text)
        reachable = [False] * (n + 1)
        reachable[0] = True
        for end in range(1, n + 1):
                for start in range(end):
                        if reachable[start] and text[start:end] in words:
                                reachable[end] = True
                                break
        return reachable[n]


def word_break_all(text, dictionary):
        "كل التقطيعات الممكنة."
        text = str(text)
        words = set(str(word) for word in dictionary)
        memo = {}

        def build(position):
                if position == len(text):
                        return [[]]
                if position in memo:
                        return memo[position]
                results = []
                for end in range(position + 1, len(text) + 1):
                        piece = text[position:end]
                        if piece in words:
                                for rest in build(end):
                                        results.append([piece] + rest)
                memo[position] = results
                return results

        return [" ".join(parts) for parts in build(0)]


def min_words_split(text, dictionary):
        "أقل عدد كلمات للتقطيع، أو -1."
        if not word_break(text, dictionary):
                return -1
        text = str(text)
        words = set(str(word) for word in dictionary)
        n = len(text)
        best = [None] * (n + 1)
        best[0] = 0
        for end in range(1, n + 1):
                for start in range(end):
                        if best[start] is not None and text[start:end] in words:
                                candidate = best[start] + 1
                                if best[end] is None or candidate < best[end]:
                                        best[end] = candidate
        return best[n]


def longest_dict_word(text, dictionary):
        "أطول كلمة قاموسية بادئة للنص، أو None."
        text = str(text)
        words = set(str(word) for word in dictionary)
        best = None
        for end in range(1, len(text) + 1):
                piece = text[:end]
                if piece in words and (best is None or len(piece) > len(best)):
                        best = piece
        return best


__all__ = [
        "word_break", "word_break_all", "min_words_split", "longest_dict_word",
]
