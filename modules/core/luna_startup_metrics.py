"""Startup, page-navigation and resource metrics in a unified bounded JSONL log (system #24).

Covers the collection half of the audit gap for system 24 (observability):
"جمع زمن الإقلاع والصفحات واستعمال الموارد في سجل موحد وعرضه في لوحة VEIO".
العرض في اللوحة يبقى مسؤولية طبقة الواجهة؛ هذا الموديول يسجّل ويحدّ ويخلّص فقط.

Design:
- injectable monotonic/wall clocks so every duration is deterministic in tests;
- psutil optional: when it is missing, resource sampling records that it was
  unavailable instead of failing (المراقبة لا تُعطّل التطبيق أبدًا);
- bounded JSONL event log with size-based rotation keeping the newest half;
- dependency-free summarization (percentiles + per-page counters).
"""

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

try:  # psutil اختياري تمامًا — غيابه يعني تعطّل عينات الموارد فقط.
    import psutil  # type: ignore
except ImportError:  # pragma: no cover - depends on environment
    psutil = None  # type: ignore[assignment]

SCHEMA_VERSION = 1

KIND_STARTUP_STAGE = "startup_stage"
KIND_STARTUP_TOTAL = "startup_total"
KIND_PAGE = "page"
KIND_RESOURCES = "resources"

_MAX_NAME_CHARS = 128
_MAX_NOTE_CHARS = 500


def percentile(values: list[float], p: float) -> float | None:
    """مئين باستقراء خطي (نفس دلالات numpy الخطية) — None لقائمة فارغة."""
    if not values:
        return None
    if not 0.0 <= p <= 100.0:
        raise ValueError("p_out_of_range")
    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])
    rank = (len(ordered) - 1) * (p / 100.0)
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    fraction = rank - low
    return float(ordered[low]) * (1.0 - fraction) + float(ordered[high]) * fraction


@dataclass
class MetricsConfig:
    """حدود الجامع: مسار السجل الموحد وسقوفه وفاصل عينات الموارد."""

    path: Path | None = None
    max_bytes: int = 5_242_880
    max_events: int = 20_000
    resource_min_interval: float = 1.0
    session_id: str = ""


class StartupMetrics:
    """جامع مقاييس الإقلاع والصفحات والموارد — كتابة JSONL محدودة بلا اعتماديات."""

    def __init__(
        self,
        config: MetricsConfig | None = None,
        *,
        clock: Callable[[], float] = time.monotonic,
        wall: Callable[[], float] = time.time,
        psutil_module: Any = psutil,
    ) -> None:
        self._config = config or MetricsConfig()
        self._clock = clock
        self._wall = wall
        self._psutil = psutil_module
        self._started_at = clock()
        self._last_mark_at = self._started_at
        self._stages: dict[str, float] = {}
        self._stages_order: list[str] = []
        self._pages: dict[str, dict[str, float]] = {}
        self._finished_total: float | None = None
        self._resources_unavailable_reported = False
        self._last_resource_wall = 0.0
        self._buffer: list[dict[str, Any]] = []

    def _event(self, kind: str, data: dict[str, Any]) -> dict[str, Any]:
        event: dict[str, Any] = {
            "schema": SCHEMA_VERSION,
            "kind": kind,
            "wall": round(self._wall(), 6),
            "data": data,
        }
        if self._config.session_id:
            event["session"] = self._config.session_id
        return event

    def mark_stage(self, name: str, note: str = "") -> float:
        """يدوّن مرحلة إقلاع بالمدة منذ العلامة السابقة ويعيد المدة بالثواني."""
        if not name or len(name) > _MAX_NAME_CHARS:
            raise ValueError("stage_name_invalid")
        now = self._clock()
        duration = max(0.0, now - self._last_mark_at)
        self._stages[name] = round(duration, 6)
        if name not in self._stages_order:
            self._stages_order.append(name)
        self._last_mark_at = now
        data: dict[str, Any] = {"stage": name, "seconds": self._stages[name]}
        if note:
            data["note"] = note[:_MAX_NOTE_CHARS]
        self._buffer.append(self._event(KIND_STARTUP_STAGE, data))
        return self._stages[name]

    def finish_startup(self) -> float:
        """يغلق الإقلاع ويدوّن المدة الكلية مرة واحدة (الاستدعاءات اللاحقة تُتجاهل)."""
        if self._finished_total is None:
            self._finished_total = round(max(0.0, self._clock() - self._started_at), 6)
            self._buffer.append(self._event(KIND_STARTUP_TOTAL, {"seconds": self._finished_total}))
        return self._finished_total

    def record_page(self, page: str, duration_ms: float) -> None:
        """يدوّن فتح صفحة بمدة الرسم — عدّاد ومجموم وإقصى لكل صفحة."""
        if not page or len(page) > _MAX_NAME_CHARS:
            raise ValueError("page_name_invalid")
        ms = max(0.0, float(duration_ms))
        bucket = self._pages.setdefault(page, {"count": 0.0, "total_ms": 0.0, "max_ms": 0.0})
        bucket["count"] += 1
        bucket["total_ms"] += ms
        bucket["max_ms"] = max(bucket["max_ms"], ms)
        self._buffer.append(self._event(KIND_PAGE, {"page": page, "ms": round(ms, 3)}))

    def sample_resources(self, *, force: bool = False) -> dict[str, Any] | None:
        """عينة موارد (CPU% وRSS بالميغابايت) عند توفر psutil وفاصل زمني أدنى."""
        now = self._wall()
        if not force and (now - self._last_resource_wall) < self._config.resource_min_interval:
            return None
        self._last_resource_wall = now
        if self._psutil is None or not hasattr(self._psutil, "Process"):
            self._report_unavailable("psutil_missing")
            return None
        try:
            process = self._psutil.Process()
            rss_mb = process.memory_info().rss / (1024.0 * 1024.0)
            cpu_percent = process.cpu_percent(interval=None)
        except Exception:  # عينة الموارد لا تُعطّل التطبيق أبدًا
            self._report_unavailable("psutil_error")
            return None
        sample = {
            "available": True,
            "cpu_percent": round(float(cpu_percent), 3),
            "rss_mb": round(float(rss_mb), 3),
        }
        self._buffer.append(self._event(KIND_RESOURCES, sample))
        return sample

    def _report_unavailable(self, reason: str) -> None:
        if self._resources_unavailable_reported:
            return
        self._resources_unavailable_reported = True
        self._buffer.append(self._event(KIND_RESOURCES, {"available": False, "reason": reason}))

    def snapshot(self) -> dict[str, Any]:
        """حالة الذاكرة الحالية بلا قراءة ملفات — للعرض الحي في اللوحة."""
        pages = {
            name: {
                "count": int(bucket["count"]),
                "total_ms": round(bucket["total_ms"], 3),
                "max_ms": round(bucket["max_ms"], 3),
                "avg_ms": round(bucket["total_ms"] / bucket["count"], 3) if bucket["count"] else 0.0,
            }
            for name, bucket in self._pages.items()
        }
        return {
            "startup_finished": self._finished_total is not None,
            "startup_total_seconds": self._finished_total,
            "stages": {name: self._stages[name] for name in self._stages_order},
            "pages": pages,
        }

    def save(self, path: Path | None = None) -> int:
        """يكتب الأحداث المعلقة JSONL مع تدوير حسب الحجم — ويعيد عدد الأحداث المكتوبة."""
        target = path if path is not None else self._config.path
        if target is None:
            return 0  # بلا مسار: الأحداث تبقى في الذاكرة ولا تُفقد بصمت
        if not self._buffer:
            return 0
        target = Path(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        _rotate_if_needed(target, self._config.max_bytes, self._config.max_events)
        written = 0
        with target.open("a", encoding="utf-8") as handle:
            for event in self._buffer:
                handle.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")
                written += 1
        self._buffer.clear()
        return written


def _rotate_if_needed(path: Path, max_bytes: int, max_events: int) -> None:
    """تدوير مغلق: عند تجاوز الحد يُحتفظ بالنصف الأحدث فقط داخل نفس الملف."""
    try:
        if not path.is_file() or path.stat().st_size <= max_bytes:
            return
        lines = path.read_text(encoding="utf-8").splitlines()
        keep = max(1, max_events // 2)
        newest = lines[-keep:]
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text("\n".join(newest) + ("\n" if newest else ""), encoding="utf-8")
        tmp.replace(path)
    except OSError:
        return  # فشل التدوير لا يمنع تسجيل أحداث جديدة


def load_summary(path: Path, *, max_lines: int = 50_000) -> dict[str, Any]:
    """ملخص من ملف JSONL: آخر إقلاع، مراحله، عدادات الصفحات، وعينات الموارد."""
    p = Path(path)
    if not p.is_file():
        return {
            "startup_total_seconds": None,
            "startup_stages": {},
            "pages": {},
            "resources": {"samples": 0, "available": False, "cpu_avg": None, "rss_avg_mb": None},
            "events_read": 0,
            "truncated": False,
        }

    stages: dict[str, float] = {}
    total: float | None = None
    page_events: dict[str, list[float]] = {}
    cpu_values: list[float] = []
    rss_values: list[float] = []
    read = 0
    truncated = False

    with p.open("r", encoding="utf-8") as handle:
        for line in handle:
            if read >= max_lines:
                truncated = True
                break
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue  # سطر تالف يُتجاهل — الملخص لا يفشل لسطر واحد
            if not isinstance(event, dict):
                continue
            read += 1
            kind = event.get("kind")
            data = event.get("data") or {}
            if not isinstance(data, dict):
                continue
            if kind == KIND_STARTUP_TOTAL and isinstance(data.get("seconds"), (int, float)):
                total = float(data["seconds"])
            elif kind == KIND_STARTUP_STAGE and isinstance(data.get("stage"), str) and isinstance(data.get("seconds"), (int, float)):
                stages[data["stage"]] = float(data["seconds"])
            elif kind == KIND_PAGE and isinstance(data.get("page"), str) and isinstance(data.get("ms"), (int, float)):
                page_events.setdefault(data["page"], []).append(float(data["ms"]))
            elif kind == KIND_RESOURCES and data.get("available") is True:
                if isinstance(data.get("cpu_percent"), (int, float)):
                    cpu_values.append(float(data["cpu_percent"]))
                if isinstance(data.get("rss_mb"), (int, float)):
                    rss_values.append(float(data["rss_mb"]))

    pages_summary: dict[str, Any] = {}
    for name, values in page_events.items():
        pages_summary[name] = {
            "count": len(values),
            "total_ms": round(sum(values), 3),
            "avg_ms": round(sum(values) / len(values), 3),
            "max_ms": round(max(values), 3),
            "p95_ms": round(percentile(values, 95.0) or 0.0, 3),
        }

    resources: dict[str, Any] = {
        "samples": len(cpu_values) or len(rss_values),
        "available": bool(cpu_values or rss_values),
        "cpu_avg": round(sum(cpu_values) / len(cpu_values), 3) if cpu_values else None,
        "cpu_p95": round(percentile(cpu_values, 95.0), 3) if cpu_values else None,
        "rss_avg_mb": round(sum(rss_values) / len(rss_values), 3) if rss_values else None,
        "rss_max_mb": round(max(rss_values), 3) if rss_values else None,
    }

    return {
        "startup_total_seconds": total,
        "startup_stages": stages,
        "pages": pages_summary,
        "resources": resources,
        "events_read": read,
        "truncated": truncated,
    }


__all__ = [
    "SCHEMA_VERSION",
    "KIND_STARTUP_STAGE",
    "KIND_STARTUP_TOTAL",
    "KIND_PAGE",
    "KIND_RESOURCES",
    "MetricsConfig",
    "StartupMetrics",
    "percentile",
    "load_summary",
]

