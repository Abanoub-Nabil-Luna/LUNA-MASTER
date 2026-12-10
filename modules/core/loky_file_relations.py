"""Catalog feature: LOKY-083 (ذاكرة العلاقات بين الملفات).

ذاكرة ارتباطات الملفات من الاستخدام الفعلي: كل فتح متتالٍ لملفين في نفس
الجلسة يرفع علاقتهما، وتُرجع الملفات الأقرب ارتباطًا — رسم بياني قواميس
خالص بلا شبكة. الفهرسة فقط: لا نقل ملفات ولا لمس للقرص.
"""
from __future__ import annotations

FEATURE_ID = "LOKY-083"
FEATURE_NAME = "ذاكرة العلاقات بين الملفات"


def _norm(path: str) -> str:
    return str(path or "").strip().replace("\\", "/").lower()


class FileRelationsMemory:
    """عدّ تكرار الأزواج — العلاقة قوة مشاهدات مشتركة، بلا ادعاء دلالة."""

    def __init__(self):
        self._counts: dict = {}

    def record_pair(self, file_a, file_b) -> dict:
        a, b = _norm(file_a), _norm(file_b)
        if not a or not b or a == b:
            return {"status": "error_invalid_pair"}
        self._counts.setdefault(a, {})
        self._counts.setdefault(b, {})
        self._counts[a][b] = self._counts[a].get(b, 0) + 1
        self._counts[b][a] = self._counts[b].get(a, 0) + 1
        return {"status": "ok"}

    def record_sequence(self, paths) -> int:
        seq = [_norm(p) for p in (paths or []) if _norm(p)]
        recorded = 0
        for i in range(len(seq) - 1):
            if self.record_pair(seq[i], seq[i + 1])["status"] == "ok":
                recorded += 1
        return recorded

    def related(self, path, min_count=1) -> list:
        a = _norm(path)
        key = a if a in self._counts else self._resolve_by_basename(a)
        items = [
            {"file": other.rsplit("/", 1)[-1], "count": count}
            for other, count in (self._counts.get(key) or {}).items()
            if count >= min_count
        ]
        return sorted(items, key=lambda x: (-x["count"], x["file"]))

    def _resolve_by_basename(self, name: str):
        if not name or "/" in name:
            return None
        matches = sorted(k for k in self._counts if k.rsplit("/", 1)[-1] == name)
        return matches[0] if matches else None

    def top_pairs(self, n=3) -> list:
        pairs = []
        seen = set()
        for a, others in self._counts.items():
            for b, count in others.items():
                key = tuple(sorted((a, b)))
                if key in seen:
                    continue
                seen.add(key)
                pairs.append({"a": key[0], "b": key[1], "count": count})
        return sorted(pairs, key=lambda x: (-x["count"], x["a"], x["b"]))[: max(0, int(n))]


__all__ = ["FEATURE_ID", "FEATURE_NAME", "FileRelationsMemory"]
