"""luna_boyer_moore — بحث بوير-مور.

قاعدة الحرف السيئ واللاحقة الجيدة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def build_bad_char_table(pattern):
        "آخر موضع لكل حرف في النمط."
        pattern = str(pattern)
        table = {}
        for index, char in enumerate(pattern):
                table[char] = index
        return table


def build_good_suffix_table(pattern):
        "إزاحة قاعدة اللاحقة الجيدة لكل موضع."
        pattern = str(pattern)
        size = len(pattern)
        shift = [0] * (size + 1)
        border = [0] * (size + 1)
        pos = size
        index = size + 1
        border[index] = pos
        while pos > 0:
                while index <= size and pattern[pos - 1] != pattern[index - 1]:
                        if shift[index] == 0:
                                shift[index] = index - pos
                        index = border[index]
                pos -= 1
                index -= 1
                border[index] = pos
        pos = 0
        for index in range(size + 1):
                if shift[index] == 0:
                        shift[index] = pos
                if index == border[index]:
                        pos = index - border[index]
        return shift


def boyer_moore_search(text, pattern):
        "أول موضع ظهور للنمط، أو -1."
        text = str(text)
        pattern = str(pattern)
        n = len(text)
        m = len(pattern)
        if m == 0:
                return 0
        if m > n:
                return -1
        bad = build_bad_char_table(pattern)
        good = build_good_suffix_table(pattern)
        offset = 0
        while offset <= n - m:
                index = m - 1
                while index >= 0 and pattern[index] == text[offset + index]:
                        index -= 1
                if index < 0:
                        return offset
                char_shift = index - bad.get(text[offset + index], -1)
                good_shift = good[index + 1]
                offset += max(char_shift, good_shift)
        return -1


def boyer_moore_all(text, pattern):
        "كل مواضع الظهور."
        text = str(text)
        pattern = str(pattern)
        found = []
        if not pattern or len(pattern) > len(text):
                return found
        start = boyer_moore_search(text, pattern)
        while start != -1:
                found.append(start)
                start = boyer_moore_search(text[start + 1:], pattern)
                if start != -1:
                        start += found[-1] + 1
        return found


__all__ = [
        "build_bad_char_table", "build_good_suffix_table",
        "boyer_moore_search", "boyer_moore_all",
]
