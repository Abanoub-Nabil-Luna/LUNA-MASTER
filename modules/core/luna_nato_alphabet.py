"""luna_nato_alphabet — الأبجدية الصوتية النطقية.

تهجئة لاتينية وأرقام. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

NATO = {
        "A": "Alfa", "B": "Bravo", "C": "Charlie", "D": "Delta", "E": "Echo",
        "F": "Foxtrot", "G": "Golf", "H": "Hotel", "I": "India", "J": "Juliett",
        "K": "Kilo", "L": "Lima", "M": "Mike", "N": "November", "O": "Oscar",
        "P": "Papa", "Q": "Quebec", "R": "Romeo", "S": "Sierra", "T": "Tango",
        "U": "Uniform", "V": "Victor", "W": "Whiskey", "X": "X-ray",
        "Y": "Yankee", "Z": "Zulu",
}

DIGIT_WORDS = {
        "0": "Zero", "1": "One", "2": "Two", "3": "Three", "4": "Four",
        "5": "Five", "6": "Six", "7": "Seven", "8": "Eight", "9": "Nine",
}


def spell_nato(text):
        "يهجّئ نصًا بأسماء الناتو."
        out = []
        for char in str(text).upper():
                if char in NATO:
                        out.append(NATO[char])
                elif char in DIGIT_WORDS:
                        out.append(DIGIT_WORDS[char])
                elif char == " ":
                        out.append("(space)")
        return out


def spell_join(text, separator=" - "):
        "يهجّئ ويسلس بسلسلة."
        return str(separator).join(spell_nato(text))


def from_nato_word(word):
        "يعيد الحرف أو الرقم من كلمة ناتو."
        word = str(word).strip().capitalize()
        for letter, name in NATO.items():
                if name == word:
                        return letter
        for digit, name in DIGIT_WORDS.items():
                if name == word:
                        return digit
        raise ValueError("unknown NATO word: " + str(word))


def from_nato_spelling(words):
        "يعيد النص الأصلي من تهجئة."
        out = []
        for word in words:
                if word == "(space)":
                        out.append(" ")
                else:
                        out.append(from_nato_word(word))
        return "".join(out)


def nato_map():
        "نسخة من الخريطة الكاملة."
        mapping = dict(NATO)
        mapping.update(DIGIT_WORDS)
        return mapping


__all__ = ["spell_nato", "spell_join", "from_nato_word", "from_nato_spelling", "nato_map"]
