"""luna_emoji_flags — أعلام وعواطف: أكواد Unicode وتحليل.

تحويل رموز الدول لأعلام وبحث عن رموز تعبيرية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

REGIONAL_A = 0x1F1E6


def flag_of(country_code):
    "علم دولة من رمز ISO حرفين."
    code = str(country_code or "").strip().upper()
    if len(code) != 2 or not code.isalpha():
        raise ValueError("bad country code: " + str(country_code))
    return "".join(chr(REGIONAL_A + ord(ch) - ord("A")) for ch in code)


def country_of_flag(flag):
    "رمز الدولة من علم."
    code = []
    for ch in str(flag or ""):
        point = ord(ch)
        if 0x1F1E6 <= point <= 0x1F1FF:
            code.append(chr(ord("A") + point - REGIONAL_A))
        else:
            raise ValueError("not a flag sequence")
    if len(code) != 2:
        raise ValueError("flag needs exactly two regional indicators")
    return "".join(code)


def code_points(text):
    "قائمة نقاط يونيكود بصيغة U+XXXX."
    out = []
    for ch in str(text or ""):
        out.append("U+" + format(ord(ch), "04X"))
    return out


def is_emoji(ch):
    "هل الرمز خارج النطاق النصي الأساسي؟"
    point = ord(str(ch)[0])
    return (point > 0x2FFF and point not in range(0x3000, 0x9FFF + 1)) or 0x2600 <= point <= 0x27BF


SMILEYS = {
    "smile": "🙂", "grin": "😀", "joy": "😂", "wink": "😉",
    "cry": "😢", "sob": "😭", "heart": "❤", "fire": "🔥",
    "star": "⭐", "check": "✅", "cross": "❌", "warning": "⚠",
    "rocket": "🚀", "eyes": "👀", "thinking": "🤔", "party": "🎉",
}


def by_name(name):
    "رمز تعبيري بالاسم أو None."
    return SMILEYS.get(str(name or "").strip().lower())


def find_emoji(text):
    "الرموز التعبيرية المعروفة الموجودة في نص."
    found = []
    for name, emoji in SMILEYS.items():
        if emoji in str(text or ""):
            found.append(name)
    return found


def strip_emoji(text):
    "يزيل الرموز المعروفة من نص."
    out = str(text or "")
    for emoji in SMILEYS.values():
        out = out.replace(emoji, "")
    return out


def count_emoji(text):
    "عدد الرموز المعروفة في نص."
    total = 0
    remaining = str(text or "")
    for emoji in SMILEYS.values():
        total += remaining.count(emoji)
    return total


def spacing_fix(text):
    "يفصل الرموز التعبيرية عن الكلمات بمسافة."
    out = str(text or "")
    for emoji in sorted(SMILEYS.values(), key=len, reverse=True):
        out = out.replace(emoji, " " + emoji + " ")
    return " ".join(out.split())


__all__ = [
    "REGIONAL_A", "SMILEYS", "flag_of", "country_of_flag", "code_points",
    "is_emoji", "by_name", "find_emoji", "strip_emoji", "count_emoji",
    "spacing_fix",
]
