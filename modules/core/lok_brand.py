"""اسم المساعد المعروض للمستخدم: «LUNA / لونا» (كان «LOKY / لوكي»).

مبدأ التغيير: الاسم الجديد بيظهر في كل حاجة المستخدم بيشوفها، والاسم القديم لسه شغّال كأمر إدخال
(عشان كل الأوامر القديمة زي «شخصية لوكي …» تفضل تشتغل). أسماء الملفات والمتغيرات (LOKY_*) ما اتغيّرتش.
"""
from __future__ import annotations

import re

BRAND_AR = "لونا"
BRAND_EN = "LUNA"

_AR_LETTER = "؀-ۿ"
# «LOKY» ككلمة لوحدها (مش LOKY_API_KEY ولا LOKY.zip ولا LOKY-V5) و«لوكي» بالعربي
_DISPLAY_EN = re.compile(r"(?<![A-Za-z0-9_])LOKY(?![A-Za-z0-9_.\-/\\])")
_DISPLAY_AR = re.compile("(?:لوكي|ليو)")
_INPUT_AR = re.compile(rf"(?<![{_AR_LETTER}])(?:لونا|ليو|LUNA|LOKY)(?![{_AR_LETTER}])", re.I)


def brandify(text) -> str:
    """للعرض: بدّل اسم المساعد القديم بالجديد (ما بيلمسش أسماء المتغيرات/الملفات)."""
    s = str(text if text is not None else "")
    s = _DISPLAY_AR.sub(BRAND_AR, s)
    return _DISPLAY_EN.sub(BRAND_AR, s)


def normalize_input(text) -> str:
    """للإدخال: «LUNA» أو «لونا» → اسم الأمر القديم «لوكي» عشان كل الأوامر والـ regex القديمة تشتغل بالاسم الجديد."""
    return _INPUT_AR.sub("لوكي", str(text if text is not None else ""))
