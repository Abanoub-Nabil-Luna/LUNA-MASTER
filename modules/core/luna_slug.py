"""Stable text-slug generator with uniqueness registry (pure, Arabic-aware).

Turns titles into stable URL/file-safe slugs: تطبيع عربي (تشكيل، همزات،
تاء مربوطة)، محارف غير مسموحة تصبح شرطات، وحد أدنى للطول، وسجل تفرّد يضيف
لاحقة رقمية حتمية عند التكرار (title, title-2, title-3). بلا عشوائية —
نفس العنوان في سجل فارغ يعيد نفس الـslug دائمًا.

Design:
- slugify(title): تطبيع، إزالة المحارف غير الآمنة، شرطات، سقف طول بقص
  نظيف عند حرف كامل؛
- SlugRegistry: تسجيل تفرّد بلاحقات حتمية، وإعادة النظر (release) عند
  حذف العنصر؛
- سقوف صارمة؛ أخطاء بأكواد واضحة.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# حدود صارمة.
_MAX_SLUG = 80
_MIN_SLUG = 3
_MAX_REGISTRY = 2_000
_UNSAFE_RE = re.compile(r"[^0-9A-Za-z\u0600-\u06FF]+")
_DIACRITICS = re.compile(r"[\u064B-\u065F\u0670]")
_CHAR_MAP = {
    "\u0622": "\u0627", "\u0623": "\u0627", "\u0625": "\u0627",
    "\u0649": "\u064A", "\u0629": "\u0647", "\u0640": "",
}


class SlugError(ValueError):
    """خطأ توليد المعرّفات النصية: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def slugify(title: str, max_length: int = _MAX_SLUG) -> str:
    """يحوّل عنوانًا إلى slug آمن حتمي (تطبيع عربي + شرطات)."""
    if not isinstance(title, str):
        raise SlugError("title_invalid", "العنوان يجب أن يكون نصًا")
    if not isinstance(max_length, int) or isinstance(max_length, bool) or max_length < _MIN_SLUG or max_length > _MAX_SLUG:
        raise SlugError("max_length_invalid", "الحد الأقصى عدد صحيح بين 3 و " + str(_MAX_SLUG))
    lowered = title.strip().casefold()
    without = _DIACRITICS.sub("", lowered)
    mapped = "".join(_CHAR_MAP.get(char, char) for char in without)
    dashed = _UNSAFE_RE.sub("-", mapped).strip("-")
    collapsed = re.sub(r"-{2,}", "-", dashed)
    if not collapsed:
        raise SlugError("empty_slug", "العنوان لا ينتج معرفًا نصيًا")
    if len(collapsed) > max_length:
        cut = collapsed[:max_length]
        if cut.endswith("-"):
            cut = cut[:-1]
        if len(cut) < _MIN_SLUG:
            raise SlugError("max_length_invalid", "الحد الأقصى لا يستوعب أصغر معرف")
        collapsed = cut
    return collapsed


@dataclass
class _RegistryState:
    """حالة سجل التفرّد: slug → عدد النسخ الصادرة."""

    issued: dict[str, int] = field(default_factory=dict)


class SlugRegistry:
    """سجل تفرّد: لاحقات رقمية حتمية عند التصادم، وإفلات عند الحذف."""

    def __init__(self) -> None:
        self._state = _RegistryState()

    def __len__(self) -> int:
        return len(self._state.issued)

    def issue(self, title: str, max_length: int = _MAX_SLUG) -> str:
        """يصدر slug فريدًا للعنوان: الأساس ثم -2 و-3 عند التصادم."""
        if len(self._state.issued) >= _MAX_REGISTRY:
            raise SlugError("capacity_full", "سجل التفرّد ممتلئ: " + str(_MAX_REGISTRY))
        base = slugify(title, max_length=max_length)
        count = self._state.issued.get(base, 0)
        if count == 0:
            self._state.issued[base] = 1
            return base
        suffix = count + 1
        while True:
            candidate = base + "-" + str(suffix)
            if candidate not in self._state.issued:
                self._state.issued[base] = suffix
                self._state.issued[candidate] = 1
                return candidate
            suffix += 1

    def release(self, slug: str) -> bool:
        """يُفلِت slug بعد حذف صاحبه؛ يعيد هل كان مسجلًا."""
        if not isinstance(slug, str) or not slug:
            raise SlugError("slug_invalid", "المعرف نص غير فارغ")
        if slug not in self._state.issued:
            return False
        del self._state.issued[slug]
        return True

    def is_taken(self, slug: str) -> bool:
        """هل المعرف محجوز حاليًا؟"""
        if not isinstance(slug, str) or not slug:
            raise SlugError("slug_invalid", "المعرف نص غير فارغ")
        return slug in self._state.issued


__all__ = [
    "SlugError",
    "SlugRegistry",
    "slugify",
]
