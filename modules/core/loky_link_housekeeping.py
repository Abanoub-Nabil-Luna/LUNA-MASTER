# -*- coding: utf-8 -*-
"""صيانة دورية موحدة لبيانات الرفيق (companion housekeeping).

يجمع المهام الدورية في مكان واحد: تقليم المقاييس، تقليم الحصص
القديمة، ضغط سجل الإشعارات. كل مهمة آمنة للفشل الجزئي: تعطُّل واحدة
لا يمنع البقية، والنتيجة تقرر بما نجح.

يستدعيه الخادم دوريًا (أو المالك يدويًا) — لا جدولة داخلية هنا.
"""

from __future__ import annotations

import os
import time
from typing import Any, Callable, Dict, List, Optional


class CompanionHousekeeping:
    """منسق مهام الصيانة. كل مهمة دالة حقنة — تسهيل الاختبار والتخصيص."""

    def __init__(self, now=time.time):
        self._now = now
        self._tasks: Dict[str, Callable[[], Dict[str, Any]]] = {}

    def register(self, name: str, fn: Callable[[], Dict[str, Any]]) -> None:
        """يسجل مهمة بالاسم. الاسم التقني فقط (a-z0-9_)."""
        if not name or not all(c.isalnum() or c == "_" for c in name):
            return  # تجاهل صامت لاسم غير صالح — الصيانة لا تتحول لأداة هجوم
        self._tasks[name] = fn

    def run_all(self) -> Dict[str, Any]:
        """يشغل كل المهام. لا يرمي أبدًا — يجمع الأخطاء في النتيجة."""
        started = int(self._now())
        results: List[Dict[str, Any]] = []
        ok_count = 0
        err_count = 0
        for name in sorted(self._tasks.keys()):
            fn = self._tasks[name]
            try:
                r = fn()
                if isinstance(r, dict) and r.get("ok"):
                    ok_count += 1
                    results.append({"task": name, "ok": True, "detail": r.get("detail", "")})
                else:
                    err_count += 1
                    detail = ""
                    if isinstance(r, dict):
                        detail = str(r.get("error", ""))[:200]
                    results.append({"task": name, "ok": False, "detail": detail})
            except Exception as e:  # noqa: BLE001 — الصيانة لا تسقط الخادم
                err_count += 1
                results.append({"task": name, "ok": False, "detail": str(e)[:200]})
        return {
            "ok": err_count == 0,
            "started_ts": started,
            "finished_ts": int(self._now()),
            "tasks_total": len(self._tasks),
            "tasks_ok": ok_count,
            "tasks_failed": err_count,
            "results": results,
        }

    def task_names(self) -> List[str]:
        return sorted(self._tasks.keys())


def default_tasks(root_dir: str, now=time.time) -> Dict[str, Callable[[], Dict[str, Any]]]:
    """يبني المهام الافتراضية من الوحدات المتاحة — بلا استيراد صلب
    للوحدات الغائبة (كل مهمة تحمي استيرادها)."""
    tasks: Dict[str, Callable[[], Dict[str, Any]]] = {}

    def _try(name: str, import_path: str, attr: str, build: Callable[[Any], Dict[str, Any]]):
        def runner():
            import importlib
            mod = importlib.import_module(import_path)
            cls = getattr(mod, attr, None)
            if cls is None:
                return {"ok": False, "error": "الوحدة غائبة أو مغيرة"}
            obj = build(cls)
            return {"ok": True, "detail": "تمت"}
        tasks[name] = runner

    link_dir = os.path.join(root_dir, "data", "link")
    os.makedirs(link_dir, exist_ok=True)

    # 1) تقليم المقاييس (لو الوحدة موجودة)
    def prune_metrics():
        try:
            from modules.core.loky_link_metrics import CompanionMetrics, default_metrics_path
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "error": "metrics: " + str(e)[:120]}
        m = CompanionMetrics(default_metrics_path(root_dir), now=now)
        dropped = m.prune()
        return {"ok": True, "detail": "pruned=" + str(dropped)}
    tasks["prune_metrics"] = prune_metrics

    # 2) تقليم الحصص القديمة (أسطر أيام سابقة تبقى للسجل — نقصها اختياري:
    #    نتركها، لكن نضمن الملف ليس ضخمًا: قص لأحدث 14 يومًا)
    def compact_quota():
        try:
            from modules.core.loky_link_quota import default_quota_path
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "error": "quota: " + str(e)[:120]}
        path = default_quota_path(root_dir)
        if not os.path.isfile(path):
            return {"ok": True, "detail": "empty"}
        import json
        rows = []
        try:
            with open(path, "r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        item = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(item, dict) and "day" in item:
                        rows.append(item)
        except OSError as e:
            return {"ok": False, "error": str(e)[:120]}
        days = sorted({r.get("day", "") for r in rows}, reverse=True)[:14]
        keep = [r for r in rows if r.get("day") in days]
        if len(keep) == len(rows):
            return {"ok": True, "detail": "nothing"}
        tmp = path + ".part"
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                for r in keep:
                    fh.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
            os.replace(tmp, path)
        except OSError as e:
            return {"ok": False, "error": str(e)[:120]}
        return {"ok": True, "detail": "kept_days=" + str(len(days))}
    tasks["compact_quota"] = compact_quota

    return tasks
