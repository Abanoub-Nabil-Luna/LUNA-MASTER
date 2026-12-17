"""luna_decode_ways — طرق فك الترميز.

أرقام إلى حروف بعدّ الطرق. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def decode_ways(digits):
        "عدد طرق فك سلسلة أرقام (A=1..Z=26)."
        digits = str(digits)
        if not digits or digits[0] == "0":
                return 0
        previous2 = 1
        previous1 = 1
        for index in range(1, len(digits)):
            current = 0
            if digits[index] != "0":
                current += previous1
            pair = int(digits[index - 1:index + 1])
            if 10 <= pair <= 26:
                current += previous2
            previous2, previous1 = previous1, current
            if current == 0:
                return 0
        return previous1


def decode_all_messages(digits, limit=50):
        "أول رسائل فك ممكنة."
        digits = str(digits)
        if not digits or digits[0] == "0":
                return []
        results = []

        def walk(index, letters):
                if len(results) >= limit:
                        return
                if index == len(digits):
                        results.append("".join(letters))
                        return
                if digits[index] != "0":
                        letters.append(chr(ord("A") + int(digits[index]) - 1))
                        walk(index + 1, letters)
                        letters.pop()
                if index + 1 < len(digits):
                        pair = int(digits[index:index + 2])
                        if 10 <= pair <= 26:
                                letters.append(chr(ord("A") + pair - 1))
                                walk(index + 2, letters)
                                letters.pop()

        walk(0, [])
        return results


def encode_letter(letter):
        "يرمّز حرفًا إلى رقمه."
        letter = str(letter).upper()
        if len(letter) != 1 or not "A" <= letter <= "Z":
                raise ValueError("letter must be A-Z")
        return ord(letter) - ord("A") + 1


def decode_single(code):
        "يفك رقم واحد إلى حرف."
        code = int(code)
        if not (1 <= code <= 26):
                raise ValueError("code must be 1..26")
        return chr(ord("A") + code - 1)


__all__ = [
        "decode_ways", "decode_all_messages",
        "encode_letter", "decode_single",
]
