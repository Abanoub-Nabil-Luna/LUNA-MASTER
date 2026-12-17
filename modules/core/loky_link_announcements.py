# -*- coding: utf-8 -*-
"""إعلانات الخادم للرفيق (companion announcements).

رسائل من المالك عبر شاشة الخادم إلى أجهزته: "سأعيد تشغيل الخادم"،
"نسخة جديدة"، إلخ. تخزين JSONL بذرية، حد عمر (7 أيام)، بلا أسرار
وبلا HTML — نص عادي فقط. العميل يسحبها مع نبضته.

القرارات: إضافة (حد طول ونوع)، قراءة (غير المنتهية)، تنظيف (القديم).
"""

from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, List, Optional

MAX_ANNOUNCEMENT_CHARS = 200
MAX_ACTIVE = 10
LIFETIME_SECONDS = 7 * 24 * 3600


class CompanionAnnouncements:
    def __init__(self, path: str, now=time.time):
        self.path = path
        self._now = now

    # ---------- الكتابة ----------

    def publish(self, text: str, author: str = "owner") -> Dict[str, Any]:
        """ينشر إعلانًا جديدًا. نص عادي فقط، حد 200 حرف."""
        if not isinstance(text, str):
            return {"ok": False, "error": "النص مطلوب"}
        clean = " ".join(text.split())
        if not clean:
            return {"ok": False, "error": "النص فارغ"}
        if len(clean) > MAX_ANNOUNCEMENT_CHARS:
            return {"ok": False, "error": "النص أطول من " + str(MAX_ANNOUNCEMENT_CHARS) + " حرفًا"}
        author = " ".join(str(author).split())[:40] if isinstance(author, str) else "owner"
        entries = self._read_all()
        # أزح المنتهية عند النشر (نظافة مدمجة).
        entries = [e for e in entries if not self._expired(e)]
        if len(entries) >= MAX_ACTIVE:
            # أهجر الأقدم.
            entries.sort(key=lambda e: e.get("ts", 0))
            entries = entries[-(MAX_ACTIVE - 1):]
        entry = {
            "id": "a" + format(int(self._now() * 1000) & 0xFFFFFFFF, "x"),
            "text": clean,
            "author": author or "owner",
            "ts": int(self._now()),
        }
        entries.append(entry)
        self._write_all(entries)
        return {"ok": True, "id": entry["id"], "text": entry["text"]}

    def clear_all(self) -> int:
        """يمسح كل الإعلانات (أداة مالك). يعيد العدد المحذوف."""
        entries = self._read_all()
        n = len(entries)
        if n:
            self._write_all([])
        return n

    # ---------- القراءة ----------

    def active(self) -> List[Dict[str, Any]]:
        """الإعلانات غير المنتهية، الأحدث أولًا، بلا حقول زائدة."""
        entries = [e for e in self._read_all() if not self._expired(e)]
        entries.sort(key=lambda e: e.get("ts", 0), reverse=True)
        return [
            {"id": e.get("id", ""), "text": e.get("text", ""),
             "author": e.get("author", ""), "ts": e.get("ts", 0),
             "age_seconds": int(self._now() - e.get("ts", self._now()))}
            for e in entries
        ]

    # ---------- الداخلية ----------

    def _expired(self, e: Dict[str, Any]) -> bool:
        try:
            return (self._now() - float(e.get("ts", 0))) > LIFETIME_SECONDS
        except (TypeError, ValueError):
            return True

    def _read_all(self) -> List[Dict[str, Any]]:
        if not os.path.isfile(self.path):
            return []
        out: List[Dict[str, Any]] = []
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(obj, dict) and "text" in obj:
                        out.append(obj)
        except OSError:
            return []
        return out

    def _write_all(self, entries: List[Dict[str, Any]]) -> None:
        d = os.path.dirname(self.path)
        if d:
            os.makedirs(d, exist_ok=True)
        tmp = self.path + ".part"
        with open(tmp, "w", encoding="utf-8") as fh:
            for e in entries:
                fh.write(json.dumps(e, ensure_ascii=False, separators=(",", ":")) + "\n")
        os.replace(tmp, self.path)


def default_announcements_path(root_dir: str) -> str:
    return os.path.join(root_dir, "data", "link", "companion_announcements.jsonl")
