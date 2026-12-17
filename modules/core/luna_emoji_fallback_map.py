# -*- coding: utf-8 -*-
"""خريطة بديل الإيموجي (S-ADJ) — بدائل نصية للبيئات الناقصة.

البيئات الطرفية القديمة بلا خطوط إيموجي؛ هذه الخريطة تعطي
بديلًا نصيًا لكل رمز شائع، مع خيار سقوط آمن إلى وصف بين
معقوفتين عند غياب البديل — حتمية بلا I/O.

العقد:
- التحويل: رمز معروف ⇒ بديل نصي؛ معروف بلا بديل ⇒ وصف […].
- مجهول ⇒ يُترك كما هو مع العد في التقارير.
- الدفع (batch): نص كامل ⇒ نص محوّل + إحصاء.
- أي إدخال غير نصي ⇒ خطأ صريح.
"""
from __future__ import annotations

__all__ = ["EmojiFallbackMap", "FALLBACKS", "DESCRIPTIONS"]

FALLBACKS = {
    "\u2705": "[OK]",
    "\u274c": "[X]",
    "\u26a0\ufe0f": "[!]",
    "\u26a0": "[!]",
    "\u2139\ufe0f": "[i]",
    "\u2139": "[i]",
    "\u2b50": "[*]",
    "\U0001f512": "[قفل]",
    "\U0001f680": "[إطلاق]",
    "\U0001f4ca": "[بيانات]",
    "\U0001f527": "[أداة]",
    "\U0001f4dd": "[ملاحظة]",
    "\u23f3": "[انتظار]",
    "\u2728": "[جديد]",
    "\U0001f50d": "[بحث]",
}

DESCRIPTIONS = {
    "\u2757": "علامة تعجب حمراء",
    "\U0001f914": "وجه متفكر",
    "\U0001f6e1\ufe0f": "درع",
    "\U0001f4c8": "رسم صاعد",
    "\U0001f4c9": "رسم هابط",
}


class EmojiFallbackMap:
    """خريطة بديل إيموجي: تحويل رمز مفرد أو دفع نص كامل."""

    def __init__(self) -> None:
        self._unknown: "list" = []

    def convert_char(self, char: object) -> str:
        """بديل محرف واحد: معروف⇒بديل، بلا بديل⇒وصف، مجهول⇒كما هو."""
        if not isinstance(char, str) or len(char) != 1:
            raise EmojiFallbackError(f"محرف واحد فقط: {char!r}")
        if char in FALLBACKS:
            return FALLBACKS[char]
        if char in DESCRIPTIONS:
            return f"[{DESCRIPTIONS[char]}]"
        if ord(char) > 0x2000 and not char.isalnum():
            self._unknown.append(char)
        return char

    def transform(self, text: object) -> str:
        """يحوّل نصًا كاملًا محافظًا على المحارف العادية."""
        if not isinstance(text, str):
            raise EmojiFallbackError("النص ليس سلسلة")
        converted = []
        index = 0
        while index < len(text):
            char = text[index]
            next_char = text[index + 1] if index + 1 < len(text) else ""
            pair = char + next_char
            if pair in FALLBACKS:
                converted.append(FALLBACKS[pair])
                index += 2
                continue
            converted.append(self.convert_char(char))
            index += 1
        return "".join(converted)

    def unknown_seen(self) -> "list":
        """المحارف الرمزية المجهولة — بترتيب الظهور بلا تكرار."""
        seen = []
        for char in self._unknown:
            if char not in seen:
                seen.append(char)
        return seen

    def stats(self) -> "dict":
        return {"known_fallbacks": len(FALLBACKS), "described": len(DESCRIPTIONS),
                "unknown_unique": len(self.unknown_seen())}


class EmojiFallbackError(ValueError):
    """إدخال خريطة بديل تالف — رسائل عربية."""
