# -*- coding: utf-8 -*-
"""LOKY-073 — اكتشاف الاعتماديات الخفية.

يبني رسم اعتماديات من سجلات معلنة (أداة → ما تحتاجه)، ثم يكتشف الخفي:
(1) اعتماديات ضمنية غير معلنة في السجل، (2) حلقات اعتماد،
(3) أدلة معلنة غير موجودة، (4) الاعتماديات الانتقالية الكاملة.
لا يقرأ القرص ولا يشغّل شيئًا: يعمل على السجلات المُمررة فقط.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Set, Tuple


@dataclass
class DependencyRecord:
    """سجل اعتماديات معلن: كيان واحد وما يحتاجه مباشرة."""
    name: str
    declared_requires: List[str] = field(default_factory=list)
    # أي حقول إضافية يمررها المتصل تُحفظ كما هي للعرض
    metadata: Dict[str, str] = field(default_factory=dict)


class HiddenDependencyFinder:
    """محلل اعتماديات: يكتشف الخفي من السجلات المعلنة وحدها."""

    def __init__(self, records: Iterable[DependencyRecord]) -> None:
        self._records: Dict[str, DependencyRecord] = {}
        for r in records:
            if r.name in self._records:
                raise ValueError(f"سجل مكرر للكيان: {r.name}")
            self._records[r.name] = r

    # ---------- البناء ----------

    def graph(self) -> Dict[str, List[str]]:
        """الرسم المباشر كما أُعلن."""
        return {name: list(r.declared_requires) for name, r in self._records.items()}

    def declared_but_missing(self) -> List[Tuple[str, str]]:
        """اعتماديات معلنة لكيان غير معرف في السجلات."""
        out = []
        for name, r in self._records.items():
            for dep in r.declared_requires:
                if dep not in self._records:
                    out.append((name, dep))
        return sorted(out)

    # ---------- الخفي ----------

    def hidden_dependencies(self, observed_usage: Dict[str, Set[str]]) -> List[Tuple[str, str]]:
        """اعتماديات ضمنية: كيان استُخدم فعليًا دون أن يُعلن.

        observed_usage: اسم الكيان → مجموعات الأدوات/الكيانات التي استخدمها فعليًا
        (يستخرجها المتصل من السجلات أو الجلسات؛ هذا الموديل لا يراقب شيئًا بنفسه).
        """
        hidden = []
        for name, used in observed_usage.items():
            if name not in self._records:
                continue  # استخدام لكيان غير معرف: خارج نطاق هذا التحليل
            declared = set(self._records[name].declared_requires)
            for u in sorted(used):
                if u != name and u not in declared and u in self._records:
                    hidden.append((name, u))
        return sorted(hidden)

    def transitive(self, name: str) -> Set[str]:
        """كل الاعتماديات الانتقالية لكيان (ما يحتاجه بشكل مباشر أو غير مباشر)."""
        if name not in self._records:
            raise KeyError(f"كيان غير معرف: {name}")
        seen: Set[str] = set()
        stack = list(self._records[name].declared_requires)
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            rec = self._records.get(cur)
            if not rec:
                continue
            seen.add(cur)
            stack.extend(rec.declared_requires)
        seen.discard(name)
        return seen

    def cycles(self) -> List[List[str]]:
        """حلقات الاعتماد الكاملة (كل حلقة تُرجع مرة واحدة بأصغر عنصر أولًا)."""
        result: List[List[str]] = []
        seen_cycles: Set[Tuple[str, ...]] = set()

        def dfs(node: str, path: List[str], in_path: Set[str]) -> None:
            for dep in self._records.get(node, DependencyRecord(node)).declared_requires:
                if dep not in self._records:
                    continue
                if dep in in_path:
                    i = path.index(dep)
                    cyc = tuple(path[i:] + [dep])
                    canon = self._canonical_cycle(cyc)
                    if canon not in seen_cycles:
                        seen_cycles.add(canon)
                        result.append(list(canon))
                elif dep not in path:
                    dfs(dep, path + [dep], in_path | {dep})

        for start in sorted(self._records):
            dfs(start, [start], {start})
        return result

    @staticmethod
    def _canonical_cycle(cyc: Tuple[str, ...]) -> Tuple[str, ...]:
        """تمثيل قياسي للحلقة: نزيل العنصر الأخير المكرر ونبدأ بأصغر اسم."""
        nodes = cyc[:-1] if len(cyc) > 1 and cyc[0] == cyc[-1] else cyc
        if not nodes:
            return cyc
        mi = min(range(len(nodes)), key=lambda i: nodes[i])
        return tuple(nodes[mi:] + nodes[:mi])

    # ---------- التقرير ----------

    def report(self, observed_usage: Optional[Dict[str, Set[str]]] = None) -> Dict[str, object]:
        """تقرير شامل: الرسم + كل ما خُفي، بأعداد صريحة."""
        return {
            "entities": len(self._records),
            "declared_edges": sum(len(r.declared_requires) for r in self._records.values()),
            "missing": [list(x) for x in self.declared_but_missing()],
            "hidden": [list(x) for x in self.hidden_dependencies(observed_usage or {})],
            "cycles": self.cycles(),
        }
