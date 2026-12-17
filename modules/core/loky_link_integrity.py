# -*- coding: utf-8 -*-
"""فحص سلامة بيانات الرفيق (companion integrity).

يفحص ملفات الفهارس JSONL: سطر فاسد، حقول مفقودة، أزمنة مستقبلية
مستحيلة، أحجام ملفات مرفقات غير موجودة على القرص. يقرأ فقط — لا
يصلح شيئًا (الإصلاح أدوات كل وحدة)، ويعيد تقريرًا قابلًا للعرض.

قرار مفتوح: التقرير بلا محتوى مستخدم — مسارات وأسماء تقنية فقط.
"""

from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, List, Optional


class IntegrityScanner:
    """ماسح قراءة فقط لفهارس الرفيق."""

    def __init__(self, link_dir: str, now=time.time):
        self.link_dir = link_dir
        self._now = now

    def scan(self) -> Dict[str, Any]:
        """يفحص كل الفهارس المعروفة ويعيد تقريرًا موحدًا."""
        started = int(self._now())
        files = (
            ("messages_index.jsonl", self._check_generic_index),
            ("voice_index.jsonl", self._check_voice_index),
            ("attachments_index.jsonl", self._check_attachments_index),
            ("notifications.jsonl", self._check_notifications),
            ("companion_metrics.jsonl", self._check_metrics),
            ("companion_quota.jsonl", self._check_quota),
        )
        results: List[Dict[str, Any]] = []
        total_bad = 0
        for name, checker in files:
            path = os.path.join(self.link_dir, name)
            r = checker(path)
            r["file"] = name
            total_bad += len(r["issues"])
            results.append(r)
        return {
            "ok": total_bad == 0,
            "checked_at": started,
            "files_checked": len(results),
            "total_issues": total_bad,
            "results": results,
        }

    # ---------- مساعدات مشتركة ----------

    @staticmethod
    def _iter_jsonl(path: str):
        """يعيد (رقم السطر، الكائن، سبب الفساد إن وجد)."""
        if not os.path.isfile(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as fh:
                for i, line in enumerate(fh, start=1):
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                    except ValueError:
                        yield i, None, "json-fasid"
                        continue
                    if not isinstance(obj, dict):
                        yield i, None, "layso-dict"
                        continue
                    yield i, obj, None
        except OSError:
            return

    @staticmethod
    def _missing_fields(obj: Dict[str, Any], required: tuple) -> List[str]:
        return [f for f in required if f not in obj]

    @staticmethod
    def _future_ts(ts: Any, now: float, slack: float = 3600.0) -> bool:
        try:
            return float(ts) > now + slack
        except (TypeError, ValueError):
            return False

    # ---------- الفحوصات ----------

    def _check_generic_index(self, path: str) -> Dict[str, Any]:
        issues: List[str] = []
        lines = 0
        for ln, obj, err in self._iter_jsonl(path):
            lines += 1
            if err:
                issues.append("L" + str(ln) + ": " + err)
                continue
            missing = self._missing_fields(obj, ("ts",))
            if missing:
                issues.append("L" + str(ln) + ": haqool-naqis=" + ",".join(missing))
            elif self._future_ts(obj.get("ts"), self._now()):
                issues.append("L" + str(ln) + ": ts-mustaqbal")
        return {"exists": os.path.isfile(path), "lines": lines, "issues": issues}

    def _check_voice_index(self, path: str) -> Dict[str, Any]:
        issues: List[str] = []
        lines = 0
        for ln, obj, err in self._iter_jsonl(path):
            lines += 1
            if err:
                issues.append("L" + str(ln) + ": " + err)
                continue
            missing = self._missing_fields(obj, ("file", "mime"))
            if missing:
                issues.append("L" + str(ln) + ": haqool-naqis=" + ",".join(missing))
            else:
                # ملف الصوت المشار موجود فعلًا؟
                rel = str(obj.get("file", ""))
                if rel.startswith("/") or ".." in rel:
                    issues.append("L" + str(ln) + ": masar-ghair-amien")
                else:
                    full = os.path.join(self.link_dir, "voice", rel)
                    if not os.path.isfile(full):
                        issues.append("L" + str(ln) + ": malf-mafqood")
        return {"exists": os.path.isfile(path), "lines": lines, "issues": issues}

    def _check_attachments_index(self, path: str) -> Dict[str, Any]:
        issues: List[str] = []
        lines = 0
        for ln, obj, err in self._iter_jsonl(path):
            lines += 1
            if err:
                issues.append("L" + str(ln) + ": " + err)
                continue
            missing = self._missing_fields(obj, ("stored_name", "mime", "size_bytes"))
            if missing:
                issues.append("L" + str(ln) + ": haqool-naqis=" + ",".join(missing))
                continue
            stored = str(obj.get("stored_name", ""))
            # أسماء التخزين تولد داخليًا: hex آمن.
            if "/" in stored or "\\" in stored or ".." in stored:
                issues.append("L" + str(ln) + ": ism-ghair-amien")
                continue
            full = os.path.join(self.link_dir, "uploads", stored)
            if not os.path.isfile(full):
                issues.append("L" + str(ln) + ": malf-mafqood")
                continue
            try:
                actual = os.path.getsize(full)
                claimed = int(obj.get("size_bytes", 0))
            except (TypeError, ValueError):
                issues.append("L" + str(ln) + ": hajm-ghair-sahih")
                continue
            if actual != claimed:
                issues.append("L" + str(ln) + ": hajm-mukhalif(" + str(actual) + "!=" + str(claimed) + ")")
        return {"exists": os.path.isfile(path), "lines": lines, "issues": issues}

    def _check_notifications(self, path: str) -> Dict[str, Any]:
        issues: List[str] = []
        lines = 0
        for ln, obj, err in self._iter_jsonl(path):
            lines += 1
            if err:
                issues.append("L" + str(ln) + ": " + err)
                continue
            missing = self._missing_fields(obj, ("source", "received_at"))
            if missing:
                issues.append("L" + str(ln) + ": haqool-naqis=" + ",".join(missing))
            elif self._future_ts(obj.get("received_at"), self._now()):
                issues.append("L" + str(ln) + ": ts-mustaqbal")
        return {"exists": os.path.isfile(path), "lines": lines, "issues": issues}

    def _check_metrics(self, path: str) -> Dict[str, Any]:
        issues: List[str] = []
        lines = 0
        for ln, obj, err in self._iter_jsonl(path):
            lines += 1
            if err:
                issues.append("L" + str(ln) + ": " + err)
                continue
            missing = self._missing_fields(obj, ("day", "device_id", "counters"))
            if missing:
                issues.append("L" + str(ln) + ": haqool-naqis=" + ",".join(missing))
            elif not isinstance(obj.get("counters"), dict):
                issues.append("L" + str(ln) + ": counters-laysa-dict")
        return {"exists": os.path.isfile(path), "lines": lines, "issues": issues}

    def _check_quota(self, path: str) -> Dict[str, Any]:
        issues: List[str] = []
        lines = 0
        for ln, obj, err in self._iter_jsonl(path):
            lines += 1
            if err:
                issues.append("L" + str(ln) + ": " + err)
                continue
            missing = self._missing_fields(obj, ("day", "device_id", "used"))
            if missing:
                issues.append("L" + str(ln) + ": haqool-naqis=" + ",".join(missing))
            elif not isinstance(obj.get("used"), dict):
                issues.append("L" + str(ln) + ": used-laysa-dict")
        return {"exists": os.path.isfile(path), "lines": lines, "issues": issues}

    def human_summary(self, report: Optional[Dict[str, Any]] = None) -> str:
        """سطر ملخص عربي — للعرض في التشخيص."""
        r = report or self.scan()
        if r["ok"]:
            return "السلامة سليمة: " + str(r["files_checked"]) + " ملفات بلا مشاكل"
        return "مشاكل: " + str(r["total_issues"]) + " عبر " + str(r["files_checked"]) + " ملفات — راجع التقرير"
