"""luna_slugify_ar — روابط نصية نظيفة.

عربي ولاتيني مع فاصل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

ARABIC_DIACRITICS = set("\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652")
TATWEEL = "\u0640"


def _is_arabic(char):
        "فحص حرف عربي."
        return "\u0621" <= char <= "\u064a"


def _is_latin_letter(char):
        "فحص حرف لاتيني."
        return "a" <= char <= "z" or "A" <= char <= "Z"


def slugify(text, separator="-", max_length=0):
        "يسلغ نصًا عربيًا أو لاتينيًا."
        separator = str(separator)
        out = []
        last_was_sep = True
        for char in str(text):
                if char in ARABIC_DIACRITICS or char == TATWEEL:
                        continue
                if _is_arabic(char) or _is_latin_letter(char) or char.isdigit():
                        out.append(char.lower() if _is_latin_letter(char) else char)
                        last_was_sep = False
                else:
                        if not last_was_sep and out:
                                out.append(separator)
                                last_was_sep = True
        while out and out[-1] == separator:
                out.pop()
        slug = "".join(out)
        max_length = int(max_length)
        if max_length > 0 and len(slug) > max_length:
                slug = slug[:max_length].rstrip(separator)
        return slug


def slugify_with_id(text, number, separator="-"):
        "سلغ بمعرّف رقمي في النهاية."
        base = slugify(text, separator)
        if not base:
                return str(number)
        return base + separator + str(int(number))


def unslugify(slug, separator="-"):
        "يعيد كلمات السلغ."
        return [part for part in str(slug).split(str(separator)) if part]


def slug_unique(text, existing, separator="-"):
        "يضمن تفرد السلغ بإضافة لاحقة."
        existing = set(existing)
        base = slugify(text, separator) or "item"
        candidate = base
        counter = 2
        while candidate in existing:
                candidate = base + separator + str(counter)
                counter += 1
        return candidate


def is_valid_slug(slug):
        "فحص صيغة سلغ."
        slug = str(slug)
        if not slug or slug.startswith("-") or slug.endswith("-"):
                return False
        for char in slug:
                if not (_is_arabic(char) or _is_latin_letter(char.lower()) or char.isdigit() or char == "-"):
                        return False
        return "--" not in slug


__all__ = ["slugify", "slugify_with_id", "unslugify", "slug_unique", "is_valid_slug"]
