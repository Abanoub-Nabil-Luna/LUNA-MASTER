# -*- coding: utf-8 -*-
"""تصدير بيانات الرفيق (companion export) — حق المالك في ملكية بياناته.

يجمع بيانات نصية قابلة للنقل (محفوظات شات، سجل إشعارات، مقاييس،
تدقيق) في حزمة JSON واحدة **بلا محتوى مرفقات ثنائي** (المرفقات تبقى
ملفات؛ التصدير يشير لمساراتها وأسمائها فقط).

التصدير يقرأ فقط ولا يعدل شيئًا. الحزمة تكتب بذرية إلى مجلد الطلب.
"""

from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, List, Optional


class CompanionExporter:
    """مصدّر قراءة فقط. root_dir جذر البيانات (data/link)."""

    EXPORTABLE = (
        "chat_history",   # محفوظات شات
        "notifications",  # سجل إشعارات
        "metrics",        # مقاييس يومية
        "audit",          # سجل تدقيق
    )

    def __init__(self, link_dir: str, now=time.time):
        self.link_dir = link_dir
        self._now = now

    def _read_jsonl(self, name: str, limit: int) -> List[Dict[str, Any]]:
        """يقرأ آخر limit سطرًا صالحًا. سطر فاسد يُتخطى ويُعد."""
        path = os.path.join(self.link_dir, name)
        if not os.path.isfile(path):
            return [], 0
        rows: List[Dict[str, Any]] = []
        bad = 0
        try:
            with open(path, "r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                    except ValueError:
                        bad += 1
                        continue
                    if isinstance(obj, dict):
                        rows.append(obj)
                    else:
                        bad += 1
        except OSError:
            return [], bad
        return rows[-max(1, limit):], bad

    def collect(self, limit_per_source: int = 5000) -> Dict[str, Any]:
        """يجمع الحزمة كاملة في الذاكرة (حدودي). أي مصدر فاشل يُذكر دون إسقاط البقية."""
        limit = max(1, min(50_000, int(limit_per_source)))
        bundle: Dict[str, Any] = {
            "kind": "companion_export",
            "exported_ts": int(self._now()),
            "limit_per_source": limit,
            "sources": {},
        }
        mapping = {
            "chat_history": "chat_history_index.jsonl",
            "notifications": "notifications.jsonl",
            "metrics": "companion_metrics.jsonl",
            "audit": "companion_audit.jsonl",
        }
        for key, fname in mapping.items():
            rows, bad = self._read_jsonl(fname, limit)
            bundle["sources"][key] = {
                "count": len(rows),
                "skipped_corrupt": bad,
                "rows": rows,
            }
        return bundle

    def save(self, out_dir: str, limit_per_source: int = 5000) -> Dict[str, Any]:
        """يكتب الحزمة بذرية في مجلد. يعيد المسار والحجم أو الخطأ."""
        bundle = self.collect(limit_per_source)
        try:
            os.makedirs(out_dir, exist_ok=True)
            name = "companion_export_" + time.strftime("%Y%m%d_%H%M%S", time.localtime(self._now())) + ".json"
            path = os.path.join(out_dir, name)
            tmp = path + ".part"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(bundle, fh, ensure_ascii=False, separators=(",", ":"))
            size = os.path.getsize(tmp)
            os.replace(tmp, path)
            return {"ok": True, "path": path, "size_bytes": size,
                    "sources": {k: v["count"] for k, v in bundle["sources"].items()}}
        except OSError as e:
            return {"ok": False, "error": str(e)[:200]}

    def summary(self, bundle: Optional[Dict[str, Any]] = None) -> str:
        """سطر عربي موجز عن حزمة (أو جمع جديد)."""
        b = bundle or self.collect()
        parts = []
        for key in self.EXPORTABLE:
            src = b["sources"].get(key)
            if src is None:
                continue
            parts.append(key + "=" + str(src["count"]))
        bad = sum(v.get("skipped_corrupt", 0) for v in b["sources"].values())
        return "تصدير: " + ", ".join(parts) + (" — أسطر فاسدة متخطاة: " + str(bad) if bad else "")
