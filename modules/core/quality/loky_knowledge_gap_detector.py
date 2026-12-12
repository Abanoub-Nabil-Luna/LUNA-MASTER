# -*- coding: utf-8 -*-
"""LOKY-115 — كاشف الفجوات المعرفية.

يعمل على فهرس معرفة مُمرر (موضوع → حقائق بطوابع زمنية) ويسأل أسئلة
الفجوات الصريحة: (1) مواضيع بلا أي حقائق، (2) حقائق قديمة بعد مدة
انتهاء معلنة، (3) حقائق متناقضة في الموضوع نفسه، (4) أسئلة بلا إجابة
مسجلة. الساعة مُحقونة. لا يقرأ الملفات ولا الذاكرة الحقيقية.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass
class Fact:
    """حقيقة واحدة في فهرس المعرفة."""
    text: str
    updated_at: float
    source: str = ""


@dataclass
class KnowledgeIndex:
    """فهرس: مواضيع → حقائق، وأسئلة مفتوحة."""
    topics: Dict[str, List[Fact]] = field(default_factory=dict)
    open_questions: List[str] = field(default_factory=list)


class KnowledgeGapDetector:
    """كاشف الفجوات: فحص فهرس وسرد الفجوات بأسباب صريحة."""

    def __init__(self, index: KnowledgeIndex, now_fn: Callable[[], float],
                 staleness_seconds: float = 86400.0) -> None:
        if staleness_seconds <= 0:
            raise ValueError("مدة الانتهاء يجب أن تكون موجبة")
        self._index = index
        self._now = now_fn
        self.staleness_seconds = staleness_seconds

    def empty_topics(self) -> List[str]:
        """مواضيع معلنة بلا أي حقيقة."""
        return sorted(t for t, facts in self._index.topics.items() if not facts)

    def stale_facts(self) -> List[Dict[str, object]]:
        """حقائق تجاوزت مدة الانتهاء المعلنة."""
        now = self._now()
        out = []
        for topic, facts in sorted(self._index.topics.items()):
            for f in facts:
                if now - f.updated_at > self.staleness_seconds:
                    out.append({
                        "topic": topic, "fact": f.text,
                        "age_seconds": round(now - f.updated_at, 2),
                        "source": f.source,
                    })
        return out

    def contradictions(self) -> List[Dict[str, object]]:
        """تناقضات صريحة: حقيقتان بنفس الموضوع تُنكر إحداهما الأخرى.

        القاعدة المعلنة: النفي = الحقيقة تبدأ بـ«ليس» أو تحتوي «ليس» + نفي
        النص الآخر حرفيًا. لا تحليل دلالي: مطابقة نصية معلنة فقط، والباقي
        يُترك لمراجعة بشرية في تقرير المراجحين (المشتبه بهم).
        """
        suspects: List[Dict[str, object]] = []
        topics = self._index.topics
        for topic, facts in sorted(topics.items()):
            for i in range(len(facts)):
                for j in range(i + 1, len(facts)):
                    a, b = facts[i], facts[j]
                    if self._negates(a.text, b.text) or self._negates(b.text, a.text):
                        suspects.append({
                            "topic": topic,
                            "a": a.text, "b": b.text,
                            "rule": "نفي حرفي معلن",
                        })
        return suspects

    @staticmethod
    def _negates(a: str, b: str) -> bool:
        """هل (أ) نفي لـ(ب) حرفيًا؟ القاعدة: أ = «ليس» + جوهر ب."""
        a_clean, b_clean = a.strip(), b.strip()
        if not a_clean or not b_clean:
            return False
        if a_clean.startswith("ليس") or a_clean.startswith("لا "):
            core = a_clean[3:].strip(" .،")
            return bool(core) and core in b_clean
        return False

    def unanswered_questions(self) -> List[str]:
        """الأسئلة المفتوحة المسجلة بلا إجابة في الفهرس."""
        return list(self._index.open_questions)

    def gap_report(self) -> Dict[str, object]:
        """تقرير فجوات شامل بأعداد صريحة."""
        return {
            "topics_total": len(self._index.topics),
            "empty_topics": self.empty_topics(),
            "stale_facts": self.stale_facts(),
            "contradictions": self.contradictions(),
            "unanswered_questions": self.unanswered_questions(),
            "gap_count": (
                len(self.empty_topics()) + len(self.stale_facts())
                + len(self.contradictions()) + len(self.unanswered_questions())
            ),
        }
