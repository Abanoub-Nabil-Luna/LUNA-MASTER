"""Glossary canonicalizer: maps term variants to canonical names (pure).

Keeps one canonical Arabic term per concept and maps every accepted variant
(spelling, transliteration, diacritics) to it: وحدة المصطلح أساس تقارير
متسقة — "الوكيل الذكي" و"الوكيل الذكي." و"LUNA-AGENT" قد يعودون لمصطلح
واحد. التسجيل يمنع التصادم (تنويعات مشتركة بين مصطلحين)، والترجمة الحتمية
تطبّع قبل المقارنة.

Design:
- register_term: مصطلح قياسي + تنويعات، منع تكرار التنويعات عبر المعجم؛
- canonicalize(term): القياسي أو None (لا تخمين)؛
- canonicalize_text: استبدال حتمي للمطابقات التامة للكلمات ضمن نص؛
- entries(): قائمة حتمية؛ render_glossary: عرض عربي حتمي.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# حدود صارمة.
_MAX_TERMS = 300
_MAX_TERM = 60
_MAX_VARIANTS = 12
_WORD_RE = re.compile(r"[\u0600-\u06FFa-zA-Z0-9_]+", re.UNICODE)


class GlossaryError(ValueError):
    """خطأ معجم المصطلحات: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _clean_term(value: str, code: str) -> str:
    if not isinstance(value, str):
        raise GlossaryError(code, "المصطلح نص")
    cleaned = value.strip()
    if not cleaned or len(cleaned) > _MAX_TERM:
        raise GlossaryError(code, "المصطلح نص غير فارغ ضمن السقف: " + str(_MAX_TERM))
    return cleaned


@dataclass(frozen=True)
class GlossaryTerm:
    """مصطلح قياسي بتنويعاته المقبولة."""

    canonical: str
    variants: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "canonical", _clean_term(self.canonical, "canonical_invalid"))
        if not isinstance(self.variants, tuple):
            raise GlossaryError("variants_invalid", "التنويعات مجموعة صفوف")
        if len(self.variants) > _MAX_VARIANTS:
            raise GlossaryError("too_many_variants", "التنويعات تتجاوز السقف: " + str(_MAX_VARIANTS))
        cleaned: list[str] = []
        for variant in self.variants:
            cleaned.append(_clean_term(variant, "variant_invalid"))
        if self.canonical in cleaned:
            raise GlossaryError("variant_equals_canonical", "التنويع لا يساوي المصطلح القياسي")
        if len(set(cleaned)) != len(cleaned):
            raise GlossaryError("variant_duplicate", "تنويعات مكررة داخل المصطلح")
        object.__setattr__(self, "variants", tuple(cleaned))


@dataclass
class _GlossaryState:
    """حالة المعجم: قياسي → مصطلح، وتنويع → قياسي."""

    by_canonical: dict[str, GlossaryTerm] = field(default_factory=dict)
    variant_map: dict[str, str] = field(default_factory=dict)


class Glossary:
    """معجم مصطلحات: تسجيل بلا تصادم وترجمة حتمية."""

    def __init__(self) -> None:
        self._state = _GlossaryState()

    def register(self, term: GlossaryTerm) -> None:
        """يسجل مصطلحًا وتنويعاته؛ أي تصادم يرفع خطأ برمز واضح."""
        if not isinstance(term, GlossaryTerm):
            raise GlossaryError("term_invalid", "التسجيل يتطلب GlossaryTerm")
        if len(self._state.by_canonical) >= _MAX_TERMS:
            raise GlossaryError("capacity_full", "سقف المصطلحات ممتلئ: " + str(_MAX_TERMS))
        if term.canonical in self._state.by_canonical:
            raise GlossaryError("canonical_duplicate", "المصطلح القياسي مسجل سابقًا: " + term.canonical)
        colliding = [
            variant for variant in term.variants
            if variant in self._state.variant_map or variant in self._state.by_canonical
        ]
        if colliding:
            raise GlossaryError("variant_collision", "تنويع مملوك لمصطلح آخر: " + colliding[0])
        self._state.by_canonical[term.canonical] = term
        for variant in term.variants:
            self._state.variant_map[variant] = term.canonical

    def __len__(self) -> int:
        return len(self._state.by_canonical)

    def canonicalize(self, term: str) -> str | None:
        """يعيد المصطلح القياسي أو None — بلا تخمين ولا اقتراحات."""
        cleaned = _clean_term(term, "term_invalid")
        if cleaned in self._state.by_canonical:
            return cleaned
        return self._state.variant_map.get(cleaned)

    def canonicalize_text(self, text: str) -> str:
        """يستبدل كل تنويع مكتمل الكلمة بمصطلحه القياسي حتميًا."""
        if not isinstance(text, str):
            raise GlossaryError("text_invalid", "النص يجب أن يكون نصًا")

        def replace(match: re.Match) -> str:
            word = match.group(0)
            canonical = self._state.variant_map.get(word)
            return canonical if canonical is not None else word

        return _WORD_RE.sub(replace, text)

    def entries(self) -> tuple[GlossaryTerm, ...]:
        """المصطلحات بترتيب قياسي حتمي."""
        return tuple(self._state.by_canonical[key] for key in sorted(self._state.by_canonical))

    def unresolved_variants(self) -> dict[str, str]:
        """خريطة التنويعات (للتشخيص) بترتيب مفاتيح حتمي."""
        return {key: self._state.variant_map[key] for key in sorted(self._state.variant_map)}


def render_glossary(glossary: Glossary) -> str:
    """يرندر المعجم عربيًا بشكل حتمي."""
    if not isinstance(glossary, Glossary):
        raise GlossaryError("glossary_invalid", "المُرندَر يتطلب Glossary")
    lines = ["المعجم — مصطلحات: " + str(len(glossary))]
    for term in glossary.entries():
        if term.variants:
            lines.append("- " + term.canonical + " ← " + ", ".join(term.variants))
        else:
            lines.append("- " + term.canonical)
    return "\n".join(lines)


__all__ = [
    "GlossaryError",
    "GlossaryTerm",
    "Glossary",
    "render_glossary",
]
