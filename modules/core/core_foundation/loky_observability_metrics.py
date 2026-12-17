# -*- coding: utf-8 -*-
"""سجل المقاييس الموحد لجمع بيانات المراقبة (النظام 24 — Observability Collection).

الناقص الموثق في سجل التدقيق للنظام 24 هو «الجمع لا العرض»: العرض موجود في
modules/ui/observability_panel.py (PR مدموج سابقًا #417)، وهذه الوحدة تكمل
النصف الآخر — جمع زمن الإقلاع ومدد الصفحات واستعمال الموارد في سجل موحد واحد
يغذي ذلك العرض عبر observability_snapshot() في LunaSystemDiagnostics.

المبادئ:
- مكتبة قياسية فقط: psutil اختياري تمامًا — إن غاب فتُسجَّل قراءة الموارد
  صادقة (available: False بسبب واضح) بلا أي ادعاء أو انهيار.
- بلا بيانات محادثة ولا أسرار: أسماء صفحات وأرقام وأنواع أحداث فقط، مع تنقية
  النصوص (حدود طول) وقائمة مفاتيح بيضاء لعينات الموارد.
- حلقات محكومة في الذاكرة (deques) + ملف JSONL واحد تحت logs/ مع تدوير عند
  512 ك.ب واستعادة ذيله عند البدء حتى يبقى التاريخ المتاح صادقًا.
- أي فشل كتابة لا يرفع استثناء أبدًا: يُسجَّل صادقًا في persist_state.
- خيط جمع موارد خلفي اختياري صريح (start_sampler) — لا خيوط تبدأ تلقائيًا.
"""
from __future__ import annotations

import json
import os
import threading
import time
from collections import deque
from pathlib import Path
from typing import Any, Callable

_LOGS_DIR_NAME = "logs"
_METRICS_FILE_NAME = "loky_metrics.jsonl"
_ROTATED_SUFFIX = ".1"
_MAX_FILE_BYTES = 512 * 1024
_MAX_BOOT_RECORDS = 40
_MAX_PAGE_EVENTS = 400
_MAX_RESOURCE_SAMPLES = 240
_MAX_EVENTS = 200
_RESTORE_TAIL_LINES = 200
_RESOURCE_MIN_INTERVAL_SECONDS = 5.0

# قائمة المفاتيح البيضاء لعينات الموارد — أي مفتاح آخر يُسقَط قبل التخزين.
_RESOURCE_KEYS = (
    "available", "reason", "cpu_percent", "cpu_logical_cores",
    "memory_total_bytes", "memory_available_bytes", "memory_percent",
    "swap_percent", "system_drive_percent", "uptime_seconds",
    "process_memory_rss_bytes",
)
# المفاتيح المسموح بها داخل أحداث السجل الموحد — حاجز ضد تسرب نصوص المحادثة.
_EVENT_KEYS = ("kind", "page", "seconds", "estimated", "note", "at", "session_id")

ResourceReader = Callable[[], dict[str, Any]]
MetricsClock = Callable[[], float]


def _clean_text(value: Any, limit: int) -> str:
    """نص آمن بحد طول وبلا أسطر جديدة حتى يبقى كل سجل سطر JSONL واحدًا."""
    text = str(value or "").replace("\r", " ").replace("\n", " ").strip()
    return text[:limit]


def _clean_number(value: Any) -> float | None:
    """رقم آمن (يستبعد bool وNaN وInfinity) — وإلا None بلا استثناءات."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if number != number or number in (float("inf"), float("-inf")):
        return None
    return round(number, 4)


def default_resource_reader() -> dict[str, Any]:
    """قارئ الموارد الافتراضي الاختياري عبر psutil — بلا حزم خارجية إلزامية.

    psutil اختياري: إن لم يُثبَّت فالنتيجة صادقة (available: False) بسبب واضح،
    والسجل يكمل عمله ببقية الأحداث بلا أي استثناء.
    """
    try:
        import psutil  # اختياري — لا إجبار على التثبيت
    except Exception:
        return {"available": False, "reason": "psutil_not_installed"}
    try:
        memory = psutil.virtual_memory()
        sample: dict[str, Any] = {
            "available": True,
            "cpu_percent": None,
            "memory_total_bytes": int(memory.total),
            "memory_available_bytes": int(memory.available),
            "memory_percent": round(float(memory.percent), 1),
        }
        try:
            swap = psutil.swap_memory()
            sample["swap_percent"] = round(float(swap.percent), 1)
        except Exception:
            pass
        try:
            # بلا interval: قراءة لحظية غير حاجبة — تصلح لعينات متتالية كل 5 ثوان.
            sample["cpu_percent"] = round(float(psutil.cpu_percent(interval=None)), 1)
        except Exception:
            pass
        return sample
    except Exception as exc:
        return {"available": False, "reason": type(exc).__name__}


class ObservabilityMetricsStore:
    """سجل موحد محكوم: إقلاع + صفحات + موارد، بذاكرة حلقات وملف JSONL واحد."""

    def __init__(
        self,
        project_root: str | Path,
        resource_reader: ResourceReader | None = None,
        file_name: str | Path | None = None,
        clock: MetricsClock | None = None,
    ):
        self.project_root = Path(project_root).expanduser().resolve()
        self._lock = threading.RLock()
        self._clock = clock or time.monotonic
        self.resource_reader = resource_reader  # None = القارئ الاختياري الافتراضي
        if file_name:
            self._path = Path(file_name)
        else:
            self._path = self.project_root / _LOGS_DIR_NAME / _METRICS_FILE_NAME
        self.session_id = time.strftime("%Y%m%d-%H%M%S") + f"-{os.getpid()}"
        self._events: deque[dict[str, Any]] = deque(maxlen=_MAX_EVENTS)
        self._pages: deque[dict[str, Any]] = deque(maxlen=_MAX_PAGE_EVENTS)
        self._resources: deque[dict[str, Any]] = deque(maxlen=_MAX_RESOURCE_SAMPLES)
        self._boots: deque[dict[str, Any]] = deque(maxlen=_MAX_BOOT_RECORDS)
        self._counters: dict[str, int] = {
            "boot_records": 0, "page_records": 0,
            "resource_samples": 0, "events": 0, "write_failures": 0,
        }
        self._last_resource_at = -1.0e9
        self._estimated_boot_recorded = False
        self._sampler: threading.Thread | None = None
        self._sampler_stop = threading.Event()
        self.closed = False
        self.persist_state: dict[str, Any] = {
            "ok": False, "file": _METRICS_FILE_NAME,
            "bytes": 0, "last_error": "", "restored": 0,
        }
        self._restore_tail()

    # ---------------------------------------------------------- الكتابة ---
    def _persist(self, entry: dict[str, Any]) -> None:
        """كتابة سطر JSONL واحد مع تدوير بسيط — الفشل يُسجَّل ولا يُرفع أبدًا."""
        line = json.dumps(entry, ensure_ascii=False)
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            if self._path.exists() and self._path.stat().st_size > _MAX_FILE_BYTES:
                rotated = self._path.with_name(self._path.name + _ROTATED_SUFFIX)
                try:
                    if rotated.exists():
                        rotated.unlink()
                except Exception:
                    pass
                self._path.replace(rotated)
            with self._path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")
            try:
                self.persist_state["bytes"] = self._path.stat().st_size
            except Exception:
                pass
            self.persist_state["ok"] = True
            self.persist_state["last_error"] = ""
        except Exception as exc:
            self._counters["write_failures"] = int(self._counters.get("write_failures", 0)) + 1
            self.persist_state["ok"] = False
            self.persist_state["last_error"] = type(exc).__name__

    def _restore_tail(self) -> None:
        """استعادة ذيل السجل من الملف القائم — عدّادات صادقة وأحداث أخيرة فقط."""
        try:
            if not self._path.exists():
                return
            raw_lines = self._path.read_text(encoding="utf-8").splitlines()[-_RESTORE_TAIL_LINES:]
            restored = 0
            for raw in raw_lines:
                raw = raw.strip()
                if not raw:
                    continue
                try:
                    entry = json.loads(raw)
                except Exception:
                    continue
                if not isinstance(entry, dict):
                    continue
                kind = _clean_text(entry.get("kind"), 40)
                if kind in ("boot_started", "boot_completed"):
                    if entry.get("estimated"):
                        self._estimated_boot_recorded = True
                    self._boots.append(entry)
                    self._counters["boot_records"] += 1
                elif kind == "page":
                    self._pages.append(entry)
                    self._counters["page_records"] += 1
                elif kind == "resource":
                    self._resources.append(entry)
                    self._counters["resource_samples"] += 1
                elif kind == "event":
                    self._events.append(entry)
                    self._counters["events"] += 1
                else:
                    continue
                restored += 1
            self.persist_state["restored"] = restored
        except Exception as exc:
            self.persist_state["ok"] = False
            self.persist_state["last_error"] = type(exc).__name__

    @staticmethod
    def _sanitize_entry(entry: dict[str, Any]) -> dict[str, Any]:
        """تطبيق قائمة المفاتيح البيضاء وتنقية القيم — حاجز ضد أي تسرب."""
        clean: dict[str, Any] = {}
        for key in _EVENT_KEYS:
            if key not in entry:
                continue
            value = entry[key]
            if key in ("kind", "page"):
                clean[key] = _clean_text(value, 40)
            elif key in ("note", "reason"):
                clean[key] = _clean_text(value, 120)
            elif key == "seconds":
                clean[key] = _clean_number(value)
            elif key == "estimated":
                clean[key] = bool(value)
            else:
                clean[key] = value
        return {k: v for k, v in clean.items() if v is not None or k == "seconds"}

    # -------------------------------------------------------- التسجيل ---
    def record_boot_started(self) -> None:
        """تدوين بداية قياس إقلاع (بناء الكائن أو استدعاء صريح من التطبيق)."""
        with self._lock:
            if self.closed:
                return
            entry = self._sanitize_entry({
                "kind": "boot_started", "at": time.strftime("%H:%M:%S"),
                "session_id": self.session_id,
            })
            self._boots.append(entry)
            self._counters["boot_records"] += 1
            self._persist(entry)

    def record_boot_completed(self, seconds: float, estimated: bool = False) -> None:
        """تدوين زمن إقلاع مكتمل — وestimated=True لتقدير توضيحي يُدوَّن مرة واحدة."""
        number = _clean_number(seconds)
        if number is None or number < 0.0:
            return
        with self._lock:
            if self.closed:
                return
            if estimated and self._estimated_boot_recorded:
                return
            entry = self._sanitize_entry({
                "kind": "boot_completed", "seconds": number,
                "estimated": bool(estimated), "at": time.strftime("%H:%M:%S"),
                "session_id": self.session_id,
            })
            self._boots.append(entry)
            self._counters["boot_records"] += 1
            if estimated:
                self._estimated_boot_recorded = True
            self._persist(entry)

    def record_page_loaded(self, page_name: str, seconds: float) -> None:
        """تدوين مدة تحميل صفحة باسم منقًّى وزمن رقمي — والرديئ يُتجاهل بصمت."""
        name = _clean_text(page_name, 40)
        number = _clean_number(seconds)
        if not name or number is None or number < 0.0:
            return
        with self._lock:
            if self.closed:
                return
            entry = self._sanitize_entry({
                "kind": "page", "page": name, "seconds": number,
                "at": time.strftime("%H:%M:%S"), "session_id": self.session_id,
            })
            self._pages.append(entry)
            self._counters["page_records"] += 1
            self._persist(entry)

    def record_event(self, kind: str, note: str = "") -> None:
        """تدوين حدث عام منقول (نوع وشرح قصير فقط) — بلا أي محتوى محادثة."""
        safe_kind = _clean_text(kind, 40)
        if not safe_kind:
            return
        with self._lock:
            if self.closed:
                return
            entry = self._sanitize_entry({
                "kind": "event", "page": safe_kind,
                "note": _clean_text(note, 120),
                "at": time.strftime("%H:%M:%S"), "session_id": self.session_id,
            })
            self._events.append(entry)
            self._counters["events"] += 1
            self._persist(entry)

    def record_resource_sample(self, snapshot: dict[str, Any] | None = None,
                               force: bool = False) -> dict[str, Any] | None:
        """عينة موارد واحدة مع خنق 5 ثوان — والقارئ الفاشل يعطي عينة صادقة.

        snapshot يُستعمل كما هو إن مُرّر (بعد التنقية)، وإلا فالقارئ الممرَّر،
        وإلا القارئ الاختياري الافتراضي (psutil عند توفره فقط).
        """
        with self._lock:
            if self.closed:
                return None
            now = self._clock()
            if not force and (now - self._last_resource_at) < _RESOURCE_MIN_INTERVAL_SECONDS:
                return None
            self._last_resource_at = now
        data: dict[str, Any] | None = None
        if isinstance(snapshot, dict):
            data = snapshot
        else:
            reader = self.resource_reader or default_resource_reader
            try:
                data = reader()
            except Exception as exc:
                data = {"available": False, "reason": type(exc).__name__}
        if not isinstance(data, dict):
            data = {"available": False, "reason": "invalid_reader_output"}
        clean: dict[str, Any] = {}
        for key in _RESOURCE_KEYS:
            if key not in data:
                continue
            value = data[key]
            if key == "available":
                clean[key] = bool(value)
            elif key == "reason":
                clean[key] = _clean_text(value, 120)
            else:
                number = _clean_number(value)
                if number is not None:
                    clean[key] = number
        clean.setdefault("available", False)
        entry = {"kind": "resource", "at": time.strftime("%H:%M:%S"),
                 "session_id": self.session_id, "sample": clean}
        with self._lock:
            if self.closed:
                return None
            self._resources.append(entry)
            self._counters["resource_samples"] += 1
            self._persist(entry)
        return clean

    # ------------------------------------------------------- التقارير ---
    def _page_stats(self) -> dict[str, Any]:
        """إحصاء أزمنة الصفحات: عدد ومتوسط وأقصى ومئين 95 — من الحلقة المحكومة."""
        seconds = [p["seconds"] for p in self._pages
                   if isinstance(p.get("seconds"), (int, float))]
        if not seconds:
            return {"count": 0}
        ordered = sorted(seconds)
        index = max(0, int(round(0.95 * len(ordered))) - 1)
        return {
            "count": len(ordered),
            "avg_seconds": round(sum(ordered) / len(ordered), 3),
            "max_seconds": ordered[-1],
            "p95_seconds": ordered[index],
        }

    def _boot_stats(self) -> dict[str, Any]:
        """إحصاء سجلات الإقلاع: مكتمل وتقديري وآخر زمن لكل نوع."""
        completed = [b["seconds"] for b in self._boots
                     if b.get("kind") == "boot_completed" and not b.get("estimated")]
        estimated = [b["seconds"] for b in self._boots
                     if b.get("kind") == "boot_completed" and b.get("estimated")]
        return {
            "records": len(self._boots),
            "completed_count": len(completed),
            "estimated_count": len(estimated),
            "last_completed_seconds": completed[-1] if completed else None,
            "last_estimated_seconds": estimated[-1] if estimated else None,
        }

    def summary(self) -> dict[str, Any]:
        """ملخص رقمي كامل للسجل — للفحص والاختبارات والتقارير."""
        with self._lock:
            last_resource = self._resources[-1]["sample"] if self._resources else None
            return {
                "session_id": self.session_id,
                "counters": dict(self._counters),
                "pages": self._page_stats(),
                "boot": self._boot_stats(),
                "resource_samples_kept": len(self._resources),
                "last_resource_sample": last_resource,
                "persist": {
                    "ok": bool(self.persist_state.get("ok")),
                    "file": _METRICS_FILE_NAME,
                    "bytes": int(self.persist_state.get("bytes") or 0),
                    "restored": int(self.persist_state.get("restored") or 0),
                    "last_error": self.persist_state.get("last_error") or "",
                },
            }

    def collection_summary(self) -> dict[str, Any]:
        """ما تحتاجه بطاقة الرصد الموحد لعرض حالة الجمع — صغير وآمن للعرض."""
        with self._lock:
            return {
                "available": True,
                "session_id": self.session_id,
                "stats": dict(self._counters),
                "boot": self._boot_stats(),
                "pages": self._page_stats(),
                "recent_events": list(self._events)[-10:],
                "resource_samples": len(self._resources),
                "persist": {
                    "ok": bool(self.persist_state.get("ok")),
                    "file": _METRICS_FILE_NAME,
                    "last_error": self.persist_state.get("last_error") or "",
                },
            }

    def describe(self) -> str:
        """وصف عربي قصير بحالة السجل — للتشخيص والسجلات النصية."""
        with self._lock:
            stats = self._counters
            persist_ok = "يعمل" if self.persist_state.get("ok") else "معطل"
            return (
                "سجل المقاييس الموحد (النظام 24): "
                f"{stats.get('page_records', 0)} تحميل صفحة، "
                f"{stats.get('resource_samples', 0)} قراءة موارد، "
                f"{stats.get('boot_records', 0)} سجل إقلاع، "
                f"الحفظ {persist_ok} في logs/{_METRICS_FILE_NAME}."
            )

    # -------------------------------------------------------- الخيط ---
    def start_sampler(self, interval: float = 5.0) -> bool:
        """تشغيل خيط جمع موارد خلفي صريح — لا يبدأ تلقائيًا أبدًا."""
        with self._lock:
            if self.closed or (self._sampler is not None and self._sampler.is_alive()):
                return False
        safe_interval = max(0.1, float(interval))
        self._sampler_stop.clear()

        def _loop() -> None:
            while not self._sampler_stop.wait(safe_interval):
                try:
                    self.record_resource_sample(force=True)
                except Exception:
                    # خيط الخلفية لا يُسقط التطبيق مهما حدث.
                    pass

        self._sampler = threading.Thread(
            target=_loop, name="loky-metrics-sampler", daemon=True)
        self._sampler.start()
        return True

    def stop_sampler(self) -> None:
        """إيقاف خيط الجمع الخلفي بانتظار قصير مهذب."""
        self._sampler_stop.set()
        sampler = self._sampler
        if sampler is not None and sampler.is_alive():
            sampler.join(timeout=2.0)
        self._sampler = None

    def close(self) -> None:
        """إيقاف الخيط وتدوين نهاية الجلسة — وتجاهل أي تسجيل بعدها بصمت."""
        self.stop_sampler()
        with self._lock:
            if self.closed:
                return
            self.closed = True
        try:
            self.record_event("session_end", "انتهت جلسة جمع المقاييس.")
        except Exception:
            pass


__all__ = [
    "ObservabilityMetricsStore",
    "default_resource_reader",
]
