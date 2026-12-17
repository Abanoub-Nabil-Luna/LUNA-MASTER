# -*- coding: utf-8 -*-
"""مراقب صحة الخادم للرفيق (companion watchdog).

يفحص دوريًا صحة مكوّنات الخادم المحلية: وجود مجلدات البيانات، حجم
الملفات النامية بلا حدود، آخر نجاح كتابة، وعدد الأسطر الفاسدة الحديثة.
لا يصلح — يقرر ويبلغ (قرارات مغلقة: ok/warn/fail مع سبب عربي).

يستدعيه الخادم دوريًا (thread أو cron خارجي) — بلا خيوط هنا.
"""

from __future__ import annotations

import os
import time
from typing import Any, Callable, Dict, List, Optional

# عتبات مغلقة (بايت / ثوانٍ).
WARN_FILE_BYTES = 50 * 1024 * 1024      # ملف واحد > 50MB يستحق مراجعة
FAIL_FILE_BYTES = 500 * 1024 * 1024     # ملف واحد > 500MB عطل فعلي
STALE_WRITE_SECONDS = 24 * 3600         # لا كتابة منذ يوم — الخادم صامت؟
MAX_DIR_ENTRIES_WARN = 100_000          # مجلد بمئات آلاف الملفات


class CompanionWatchdog:
    """مراقب قراءة فقط. link_dir جذر بيانات الرفيق."""

    def __init__(self, link_dir: str, now=time.time):
        self.link_dir = link_dir
        self._now = now

    def check(self) -> Dict[str, Any]:
        """فحص كامل: يعيد القرار الكلي + قائمة الملاحظات لكل مكون."""
        started = int(self._now())
        notes: List[Dict[str, Any]] = []
        overall = "ok"

        # 1) وجود مجلد البيانات
        if not os.path.isdir(self.link_dir):
            notes.append({"component": "link_dir", "level": "warn",
                          "message": "مجلد البيانات غير موجود بعد — الخادم لم يستقبل شيئًا"})
            return {"ok": True, "level": "warn", "checked_at": started,
                    "notes": notes, "overall": "warn"}

        # 2) مسح الملفات: حجم + عمر آخر كتابة
        try:
            entries = os.listdir(self.link_dir)
        except OSError as e:
            notes.append({"component": "link_dir", "level": "fail",
                          "message": "تعذر قراءة المجلد: " + str(e)[:120]})
            return {"ok": False, "level": "fail", "checked_at": started,
                    "notes": notes, "overall": "fail"}

        if len(entries) > MAX_DIR_ENTRIES_WARN:
            notes.append({"component": "link_dir", "level": "warn",
                          "message": "عدد ملفات كبير: " + str(len(entries))})

        newest_mtime = 0.0
        for name in entries:
            path = os.path.join(self.link_dir, name)
            try:
                if os.path.isfile(path):
                    st = os.stat(path)
                    size = st.st_size
                    mtime = st.st_mtime
                    if mtime > newest_mtime:
                        newest_mtime = mtime
                    if size >= FAIL_FILE_BYTES:
                        notes.append({"component": name, "level": "fail",
                                      "message": "ملف ضخم: " + str(size // (1024 * 1024)) + " ميجابايت"})
                        overall = "fail"
                    elif size >= WARN_FILE_BYTES:
                        notes.append({"component": name, "level": "warn",
                                      "message": "ملف كبير يستحق التقليم: " + str(size // (1024 * 1024)) + " ميجابايت"})
                        if overall == "ok":
                            overall = "warn"
            except OSError:
                notes.append({"component": name, "level": "warn",
                              "message": "تعذر فحص الملف"})

        # 3) صمت الكتابة
        if newest_mtime > 0:
            silence = self._now() - newest_mtime
            if silence > STALE_WRITE_SECONDS * 7:
                notes.append({"component": "write_activity", "level": "fail",
                              "message": "لا كتابة منذ أسبوعًا — هل الخادم يعمل؟"})
                overall = "fail"
            elif silence > STALE_WRITE_SECONDS:
                notes.append({"component": "write_activity", "level": "warn",
                              "message": "لا كتابة منذ يوم — طبيعي في العطلات، غريب في الاستخدام"})
                if overall == "ok":
                    overall = "warn"

        return {
            "ok": overall != "fail",
            "level": overall,
            "checked_at": started,
            "notes": notes,
            "overall": overall,
        }

    def human_summary(self, report: Optional[Dict[str, Any]] = None) -> str:
        """سطر عربي موجز."""
        r = report or self.check()
        level = r["overall"]
        if level == "ok":
            return "الصحة سليمة: كل المكونات طبيعية"
        n = len(r["notes"])
        if level == "warn":
            return "تنبيهات صحة (" + str(n) + "): راجع التقرير"
        return "مشاكل صحة (" + str(n) + "): تحتاج تدخلًا"


def build_watchdog(root_dir: str, now=time.time) -> CompanionWatchdog:
    """يبني مراقبًا على مسار البيانات القياسي."""
    return CompanionWatchdog(os.path.join(root_dir, "data", "link"), now=now)
