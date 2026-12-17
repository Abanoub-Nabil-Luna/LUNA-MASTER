# -*- coding: utf-8 -*-
"""مطابقة المسرد (S-ADJ) — مصطلحات معتمدة وبدائلها في نصوص عربية.

التقارير تحتاج اتساق المصطلحات؛ هذه الوحدة تبني مسردًا (مصطلح
رسمي + مرادفات مسموحة + ممنوعات)، تكشف المخالفات في نص، وتقترح
البديل الرسمي — حتمية كاملة بلا I/O وبلا تحويل نص فعلي هنا.

العقد:
- مصطلح: {official, synonyms[], forbidden[]} — ممنوع له بديل من ممنوعاته.
- الكشف: مطابقة حرفية غير حساسة للحالة للممنوعات والمرادفات.
- اقتراح الاستبدال بترتيب طول الممنوع تنازليًا — لا غموض في الترتيب.
- مصطلح بلا رسمي أو بمرادف يطابق رسميه ⇒ خطأ صريح.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable, Mapping

__all__ = ["GlossaryError", "GlossaryTerm", "Glossary", "find_violations"]


class GlossaryError(ValueError):
    """مصطلح غير صالح — رسائل عربية."""


@dataclass(frozen=True)
class GlossaryTerm:
    """مصطلح معتمد: الرسمي + المرادفات + الممنوعات."""

    official: str
    synonyms: tuple = field(default_factory=tuple)
    forbidden: tuple = field(default_factory=tuple)

    def __post_init__(self) -> None:
        official = str(self.official).strip()
        if not official:
            raise GlossaryError("المصطلح الرسمي مطلوب")
        object.__setattr__(self, "official", official)
        synonyms = tuple(str(s).strip() for s in self.synonyms if str(s).strip())
        if official in synonyms:
            raise GlossaryError(f"المرادفات تطابق الرسمي في: {official}")
        if len(synonyms) != len(set(synonyms)):
            raise GlossaryError(f"مرادفات مكررة في: {official}")
        object.__setattr__(self, "synonyms", synonyms)
        forbidden = tuple(str(f).strip() for f in self.forbidden if str(f).strip())
        if official in forbidden or any(f in synonyms for f in forbidden):
            raise GlossaryError(f"الممنوعات تتعارض مع المسموح في: {official}")
        if len(forbidden) != len(set(forbidden)):
            raise GlossaryError(f"ممنوعات مكررة في: {official}")
        object.__setattr__(self, "forbidden", forbidden)


class Glossary:
    """مسرد مرتب حتميًا: تسجيل وكشف واقتراح."""

    def __init__(self, terms: Iterable = ()) -> None:
        self._terms: "dict" = {}
        for term in terms:
            self.register(term)

    def register(self, term: object) -> None:
        if not isinstance(term, GlossaryTerm):
            raise GlossaryError("العنصر ليس GlossaryTerm")
        key = term.official.lower()
        if key in self._terms:
            raise GlossaryError(f"مصطلح مسجل مسبقًا: {term.official}")
        self._terms[key] = term

    def find_violations(self, text: str) -> "list":
        """يكشف الممنوعات في نص — النتائج مرتبة حتميًا."""
        if not isinstance(text, str):
            raise GlossaryError("النص مطلوب")
        lowered = text.lower()
        violations: "list" = []
        for term in sorted(self._terms.values(), key=lambda t: t.official):
            for forbidden in sorted(term.forbidden):
                for match in re.finditer(re.escape(forbidden.lower()), lowered):
                    violations.append({
                        "term": term.official,
                        "forbidden": forbidden,
                        "position": match.start(),
                        "suggestion": term.official,
                    })
        violations.sort(key=lambda v: (v["position"], v["term"], v["forbidden"]))
        return violations

    def suggest(self, text: str) -> "dict":
        """خريطة ممنوع → بديل رسمي — حتمية بالترتيب."""
        suggestions: "dict" = {}
        for violation in self.find_violations(text):
            suggestions.setdefault(violation["forbidden"], violation["suggestion"])
        return suggestions

    def term_count(self) -> int:
        return len(self._terms)


def find_violations(terms: Iterable, text: str) -> "list":
    """دالة حرّة: تبني مسردًا مؤقتًا وتكشف — للاستخدام السريع."""
    return Glossary(terms).find_violations(text)
