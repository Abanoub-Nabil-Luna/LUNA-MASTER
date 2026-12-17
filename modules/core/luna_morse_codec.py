"""luna_morse_codec — ترميز وفك شيفرة مورس مع دعم الأرقام والترقيم.

فواصل قابلة للضبط وتفكيك تلقائي. مكتبة قياسية فقط، بلا اعتماديات.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MORSE = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.",
    "G": "--.", "H": "....", "I": "..", "J": ".---", "K": "-.-", "L": ".-..",
    "M": "--", "N": "-.", "O": "---", "P": ".--.", "Q": "--.-", "R": ".-.",
    "S": "...", "T": "-", "U": "..-", "V": "...-", "W": ".--", "X": "-..-",
    "Y": "-.--", "Z": "--..",
    "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-",
    "5": ".....", "6": "-....", "7": "--...", "8": "---..", "9": "----.",
    ".": ".-.-.-", ",": "--..--", "?": "..--..", "!": "-.-.--", "/": "-..-.",
    "(": "-.--.", ")": "-.--.-", "&": ".-...", ":": "---...", ";": "-.-.-.",
    "=": "-...-", "+": ".-.-.", "-": "-....-", "_": "..--.-", '"': ".-..-.",
    "@": ".--.-.",
}
_REVERSE = {code: ch for ch, code in MORSE.items()}
_LETTER_SEP = " "
_WORD_SEP = " / "


def encode_text(text, letter_sep=_LETTER_SEP, word_sep=_WORD_SEP):
    "يرمز نصًا إلى مورس."
    words = str(text or "").upper().split()
    encoded_words = []
    for word in words:
        codes = []
        for ch in word:
            if ch in MORSE:
                codes.append(MORSE[ch])
        if codes:
            encoded_words.append(letter_sep.join(codes))
    return word_sep.join(encoded_words)


def decode_text(morse, letter_sep=_LETTER_SEP, word_sep=_WORD_SEP):
    "يفك مورس إلى نص؛ الرموز غير المعروفة تُهمل."
    data = str(morse or "").strip()
    if not data:
        return ""
    normalized = data
    if word_sep not in normalized and "  " in data:
        normalized = data.replace("   ", " / ").replace("  ", " / ")
    out_words = []
    for word in normalized.split(word_sep):
        letters = []
        for code in word.split(letter_sep):
            code = code.strip()
            if not code:
                continue
            if code in _REVERSE:
                letters.append(_REVERSE[code])
        if letters:
            out_words.append("".join(letters))
    return " ".join(out_words)


def encode_word(word):
    "ترميز كلمة واحدة بقائمة رموز."
    return [MORSE[ch] for ch in str(word or "").upper() if ch in MORSE]


def decode_word(codes):
    "فك قائمة رموز ككلمة."
    letters = [_REVERSE[c] for c in codes if c in _REVERSE]
    return "".join(letters)


def is_valid_code(code):
    "هل الرمز معروف؟"
    return str(code or "") in _REVERSE


def signal_pattern(text, dot=".", dash="-", gap=" "):
    "يرجع نمط إشارة بصري (نقاط وشرطات ومسافات)."
    encoded = encode_text(text, letter_sep=gap, word_sep=gap * 3)
    return encoded.replace(".", dot).replace("-", dash)


def timing_units(text, dot=1):
    "يرجع سلسلة أزمنة بوحدات النقطة (نقطة، شرطة 3، فجوات)."
    words = words_count(text)
    out = []
    for word_index, word in enumerate(words):
        codes = [MORSE[ch] for ch in word if ch in MORSE]
        for letter_index, code in enumerate(codes):
            for symbol_index, symbol in enumerate(code):
                out.append(dot * (1 if symbol == "." else 3))
                if symbol_index < len(code) - 1:
                    out.append(dot)
            if letter_index < len(codes) - 1:
                out.append(dot * 3)
        if word_index < len(words) - 1:
            out.append(dot * 7)
    return out


def words_count(text):
    "الكلمات القابلة للترميز."
    return [w for w in str(text or "").upper().split() if any(c in MORSE for c in w)]


__all__ = [
    "MORSE", "encode_text", "decode_text", "encode_word", "decode_word",
    "is_valid_code", "signal_pattern", "timing_units", "words_count",
]
