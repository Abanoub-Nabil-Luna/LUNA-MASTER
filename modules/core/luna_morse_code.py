"""luna_morse_code — شيفرة مورس: ترميز وفك.

أحرف لاتينية وأرقام مع فاصل كلمات "/". مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MORSE_TABLE = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".",
    "F": "..-.", "G": "--.", "H": "....", "I": "..", "J": ".---",
    "K": "-.-", "L": ".-..", "M": "--", "N": "-.", "O": "---",
    "P": ".--.", "Q": "--.-", "R": ".-.", "S": "...", "T": "-",
    "U": "..-", "V": "...-", "W": ".--", "X": "-..-", "Y": "-.--",
    "Z": "--..",
    "0": "-----", "1": ".----", "2": "..---", "3": "...--",
    "4": "....-", "5": ".....", "6": "-....", "7": "--...",
    "8": "---..", "9": "----.",
    ".": ".-.-.-", ",": "--..--", "?": "..--..", "!": "-.-.--",
    "-": "-....-", "/": "-..-.", "=": "-...-",
}

REVERSE_TABLE = {code: ch for ch, code in MORSE_TABLE.items()}
LETTER_GAP = " "
WORD_GAP = " / "


def encode(text):
    "يرمز نصًا إلى مورس."
    letters = []
    words = str(text or "").strip().upper().split()
    if not words:
        return ""
    for word in words:
        codes = []
        for ch in word:
            if ch not in MORSE_TABLE:
                raise ValueError("unsupported char: " + ch)
            codes.append(MORSE_TABLE[ch])
        letters.append(LETTER_GAP.join(codes))
    return WORD_GAP.join(letters)


def decode(morse):
    "يفك مورس إلى نص."
    morse = str(morse or "").strip()
    if not morse:
        return ""
    words = []
    for word_part in morse.split("/"):
        letters = []
        for code in word_part.strip().split():
            if code not in REVERSE_TABLE:
                raise ValueError("unknown code: " + code)
            letters.append(REVERSE_TABLE[code])
        words.append("".join(letters))
    return " ".join(words)


def is_morse(text):
    "هل النص مورس صالح؟"
    allowed = set(".-/ ")
    return bool(text) and all(ch in allowed for ch in str(text))


def can_encode(text):
    "هل كل حروف النص قابلة للترميز؟"
    try:
        encode(text)
        return True
    except ValueError:
        return False


def signal_pattern(morse, dot="·", dash="−"):
    "يعرض المورس برموز بصرية."
    morse = str(morse or "")
    return morse.replace(".", dot).replace("-", dash)


def duration_seconds(morse, unit=0.1):
    "مدة إرسال تقديرية: نقطة وحدة، شرطة ثلاث، فراغات وحدات."
    unit = float(unit)
    if unit <= 0:
        raise ValueError("unit must be positive")
    total = 0.0
    for ch in str(morse or ""):
        if ch == ".":
            total += unit
        elif ch == "-":
            total += 3 * unit
        elif ch == " ":
            total += unit
        elif ch == "/":
            total += 2 * unit
        else:
            raise ValueError("bad morse char: " + ch)
    return round(total, 4)


def most_common_letter(text):
    "أكثر حرف لاتيني تكرارًا في النص الأصلي."
    counts = {}
    for ch in str(text or "").upper():
        if ch in MORSE_TABLE and ch.isalpha():
            counts[ch] = counts.get(ch, 0) + 1
    if not counts:
        return None
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]


__all__ = [
    "MORSE_TABLE", "REVERSE_TABLE", "LETTER_GAP", "WORD_GAP",
    "encode", "decode", "is_morse", "can_encode", "signal_pattern",
    "duration_seconds", "most_common_letter",
]
