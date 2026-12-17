"""Read-only Windows-friendly system and network diagnostics for VEIO.

Uses psutil (already part of the application dependency set). Interface names,
link state, counters, and hardware utilization are reported; IP addresses,
MAC addresses, process command lines, and arbitrary remote destinations are
never collected. The optional Internet probe makes one TCP handshake to a
fixed public endpoint and must be exposed behind the central network gate.
"""
from __future__ import annotations

import os
import platform
import socket
import time
from pathlib import Path
from typing import Any


class LunaSystemDiagnostics:
    CONNECTIVITY_HOST = "1.1.1.1"
    CONNECTIVITY_PORT = 443

    def __init__(
        self,
        project_root: str | Path,
        psutil_module: Any = None,
        socket_module: Any = None,
        metrics_store: Any = None,
    ):
        self.project_root = Path(project_root).expanduser().resolve()
        self._psutil = psutil_module
        self._socket = socket_module or socket
        # تقدير الإقلاع يبدأ من لحظة البناء — لكن «بدء القياس الصريح» يظل بيد
        # التطبيق (record_boot_started) حتى لا يتغير السلوك القائم إطلاقًا.
        self._auto_boot_started = time.monotonic()
        self.metrics_store = metrics_store
        if metrics_store is None and not os.getenv("LOKY_METRICS_DISABLED", "").strip():
            # سجل المقاييس الموحد (النظام 24): إنشاء خامل بلا أي استثناءات —
            # وإن فشل يبقى None وتظل كل الوظائف القديمة كما هي تمامًا.
            store_cls: Any = None
            try:
                from core_foundation.loky_observability_metrics import ObservabilityMetricsStore as store_cls  # type: ignore[no-redef]
            except Exception:
                try:
                    from modules.core.core_foundation.loky_observability_metrics import ObservabilityMetricsStore as store_cls  # type: ignore[no-redef]
                except Exception:
                    store_cls = None
            if store_cls is not None:
                try:
                    self.metrics_store = store_cls(self.project_root)
                except Exception:
                    self.metrics_store = None
        if self.metrics_store is not None:
            try:
                self.metrics_store.record_boot_started()
            except Exception:
                pass

    # ------------------------------------------------------- سجل المراقبة الموحد
    # (المرحلة 24): زمن الإقلاع + أزمنة الصفحات + قراءة موارد واحدة، بلا بيانات
    # محادثة ولا أسرار — أسماء صفحات وأرقام فقط، وحلقات محكومة للذاكرة.
    _MAX_PAGE_EVENTS = 60

    def record_boot_started(self) -> None:
        self._boot_started = time.monotonic()
        store = getattr(self, "metrics_store", None)
        if store is not None:
            try:
                store.record_boot_started()
            except Exception:
                pass

    def record_boot_completed(self) -> float:
        started = getattr(self, "_boot_started", None)
        if started is None:
            return -1.0
        self.boot_seconds = round(time.monotonic() - started, 2)
        store = getattr(self, "metrics_store", None)
        if store is not None:
            try:
                store.record_boot_completed(self.boot_seconds)
            except Exception:
                pass
        return self.boot_seconds

    def record_page_loaded(self, page_name: str, seconds: float) -> None:
        try:
            elapsed = max(0.0, float(seconds))
        except (TypeError, ValueError):
            return
        name = str(page_name or "").strip()[:40]
        if not name:
            return
        events = getattr(self, "page_events", None)
        if events is None:
            events = self.page_events = []
        events.append({"page": name, "seconds": round(elapsed, 3),
                       "at": time.strftime("%H:%M:%S")})
        del events[:-self._MAX_PAGE_EVENTS]
        store = getattr(self, "metrics_store", None)
        if store is not None:
            try:
                store.record_page_loaded(name, round(elapsed, 3))
            except Exception:
                pass

    def resource_snapshot(self) -> dict[str, Any]:
        """قراءة موارد واحدة من نفس قارئ الصحة الموجود — بلا مسح ولا جمع عمليات."""
        try:
            health = self.system_health()
        except Exception:
            return {"available": False}
        return {"available": True, "health": health}

    def observability_snapshot(self) -> dict[str, Any]:
        """سجل موحد واحد: إقلاع + صفحات + موارد — هذا ما تعرضه لوحة حالة VEIO."""
        pages = list(getattr(self, "page_events", []) or [])
        slowest = max(pages, key=lambda e: e["seconds"]) if pages else None
        store = getattr(self, "metrics_store", None)
        if (getattr(self, "boot_seconds", None) is None
                and getattr(self, "_boot_started", None) is None
                and getattr(self, "_auto_boot_started", None) is not None):
            # تقدير إقلاع في السجل فقط (estimated=True، مرة واحدة) — بلا تعديل
            # boot_seconds حتى لا يظهر إقلاع «مكتمل» زائف في العرض الموجود.
            if store is not None:
                try:
                    store.record_boot_completed(
                        round(time.monotonic() - self._auto_boot_started, 2),
                        estimated=True)
                except Exception:
                    pass
        if store is not None:
            try:
                store.record_resource_sample(self.resource_snapshot())
            except Exception:
                pass
        collection: dict[str, Any] = {"available": False, "reason": "metrics_store_unavailable"}
        if store is not None:
            try:
                store_collection = store.collection_summary()
                if isinstance(store_collection, dict):
                    collection = store_collection
            except Exception:
                pass
        return {
            "boot_seconds": getattr(self, "boot_seconds", None),
            "page_events": pages[-10:],
            "page_events_total": len(pages),
            "slowest_page": slowest,
            "resources": self.resource_snapshot(),
            "anomalies": self.detect_anomalies(),
            "collection": collection,
        }

    def detect_anomalies(self) -> list[dict[str, Any]]:
        """كشف أعطال زمني إرشادي فوق المقاييس المحلية — قراءة فقط، بلا قرارات.

        القواعد: إقلاع أبطأ من 20 ثانية، أو صفحة تجاوزت 10 ثوان، أو ذاكرة
        متاحة أقل من 500 ميجابايت، أو استخدام معالج مستمر فوق 90%.
        كل ملاحظة سببها مقيس وواضح — إرشادية لا يقينية.
        """
        anomalies: list[dict[str, Any]] = []
        boot = getattr(self, "boot_seconds", None)
        if isinstance(boot, (int, float)) and boot > 20.0:
            anomalies.append({"kind": "slow_boot", "value": boot, "threshold": 20.0,
                              "note": "زمن الإقلاع تجاوز 20 ثانية."})
        for event in list(getattr(self, "page_events", []) or [])[-60:]:
            if event.get("seconds", 0) > 10.0:
                anomalies.append({"kind": "slow_page", "page": event.get("page"),
                                  "value": event["seconds"], "threshold": 10.0,
                                  "note": f"صفحة {event.get('page')} تجاوزت 10 ثوانٍ."})
        resources = self.resource_snapshot()
        if resources.get("available"):
            health = resources.get("health") or {}
            memory = health.get("memory") or {}
            ram_available = memory.get("available_bytes")
            if isinstance(ram_available, (int, float)) and ram_available < 500 * 1024 * 1024:
                anomalies.append({"kind": "low_memory", "value": ram_available,
                                  "threshold": 500 * 1024 * 1024,
                                  "note": "الذاكرة المتاحة أقل من 500 ميجابايت."})
            cpu = health.get("cpu_percent")
            if isinstance(cpu, (int, float)) and cpu > 90.0:
                anomalies.append({"kind": "high_cpu", "value": cpu, "threshold": 90.0,
                                  "note": "استخدام المعالج فوق 90%."})
        return anomalies[:10]


    def _psutil_module(self):
        if self._psutil is not None:
            return self._psutil
        try:
            import psutil
        except ImportError:
            return None
        self._psutil = psutil
        return psutil

    @staticmethod
    def _bytes(value: Any) -> int:
        try:
            return max(0, int(value))
        except (TypeError, ValueError, OverflowError):
            return 0

    def system_health(self) -> dict[str, Any]:
        """Collect a bounded, read-only utilization snapshot."""
        psutil = self._psutil_module()
        if psutil is None:
            return {"available": False, "reason": "psutil_not_installed"}

        try:
            cpu_percent = float(psutil.cpu_percent(interval=0.12))
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            disk_root = Path(self.project_root.anchor or self.project_root)
            disk = psutil.disk_usage(str(disk_root))
            cpu_count = psutil.cpu_count(logical=True)
            boot_time = float(psutil.boot_time())
            process_count = len(psutil.pids())
            process_rss_bytes = 0
            process_reader = getattr(psutil, "Process", None)
            if callable(process_reader):
                try:
                    process_rss_bytes = self._bytes(process_reader().memory_info().rss)
                except Exception:
                    # Per-process RSS is optional on restricted/unsupported systems.
                    process_rss_bytes = 0
        except Exception as exc:
            return {"available": False, "reason": type(exc).__name__}

        now = time.time()
        uptime_seconds = max(0, int(now - boot_time))
        result: dict[str, Any] = {
            "available": True,
            "platform": platform.system(),
            "platform_release": platform.release(),
            "cpu_percent": round(min(100.0, max(0.0, cpu_percent)), 1),
            "cpu_logical_cores": int(cpu_count or 0),
            "memory": {
                "total_bytes": self._bytes(memory.total),
                "available_bytes": self._bytes(memory.available),
                "used_bytes": self._bytes(memory.used),
                "percent": round(float(memory.percent), 1),
            },
            "swap": {
                "total_bytes": self._bytes(swap.total),
                "used_bytes": self._bytes(swap.used),
                "percent": round(float(swap.percent), 1),
            },
            "system_drive": {
                "total_bytes": self._bytes(disk.total),
                "free_bytes": self._bytes(disk.free),
                "used_bytes": self._bytes(disk.used),
                "percent": round(float(disk.percent), 1),
            },
            "uptime_seconds": uptime_seconds,
            "process_count": max(0, int(process_count)),
            "process_memory_rss_bytes": process_rss_bytes,
            "temperature": {"available": False, "reason": "platform_sensor_not_exposed"},
        }

        sensor_reader = getattr(psutil, "sensors_temperatures", None)
        if callable(sensor_reader):
            try:
                sensors = sensor_reader() or {}
                readings = []
                for sensor_name, entries in sensors.items():
                    for entry in list(entries or [])[:8]:
                        current = getattr(entry, "current", None)
                        if isinstance(current, (int, float)):
                            readings.append({
                                "sensor": str(sensor_name)[:40],
                                "label": str(getattr(entry, "label", "") or "")[:40],
                                "current_c": round(float(current), 1),
                            })
                        if len(readings) >= 24:
                            break
                    if len(readings) >= 24:
                        break
                if readings:
                    result["temperature"] = {"available": True, "readings": readings}
            except Exception:
                # Many Windows systems do not expose temperature sensors via psutil.
                pass
        return result

    def network_interfaces(self) -> dict[str, Any]:
        """Report interface link state and byte counters without exposing IP/MAC data."""
        psutil = self._psutil_module()
        if psutil is None:
            return {"available": False, "reason": "psutil_not_installed"}
        try:
            states = psutil.net_if_stats()
            counters = psutil.net_io_counters(pernic=True) or {}
        except Exception as exc:
            return {"available": False, "reason": type(exc).__name__}

        rows = []
        for name, state in sorted(states.items(), key=lambda pair: str(pair[0]).casefold()):
            counter = counters.get(name)
            rows.append({
                "name": str(name)[:80],
                "is_up": bool(getattr(state, "isup", False)),
                "speed_mbps": max(0, int(getattr(state, "speed", 0) or 0)),
                "mtu": max(0, int(getattr(state, "mtu", 0) or 0)),
                "bytes_sent": self._bytes(getattr(counter, "bytes_sent", 0)),
                "bytes_received": self._bytes(getattr(counter, "bytes_recv", 0)),
            })
        return {
            "available": True,
            "interfaces": rows[:40],
            "privacy_note": "IP and MAC addresses are intentionally omitted.",
        }

    def test_internet_connectivity(self) -> dict[str, Any]:
        """Perform one fixed-target TCP handshake; send no application payload."""
        started = time.perf_counter()
        connection = None
        try:
            connection = self._socket.create_connection(
                (self.CONNECTIVITY_HOST, self.CONNECTIVITY_PORT),
                timeout=2.5,
            )
            elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
            return {
                "reachable": True,
                "target": f"{self.CONNECTIVITY_HOST}:{self.CONNECTIVITY_PORT}",
                "latency_ms": elapsed_ms,
                "probe": "TCP handshake only; no application data sent",
            }
        except Exception as exc:
            elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
            return {
                "reachable": False,
                "target": f"{self.CONNECTIVITY_HOST}:{self.CONNECTIVITY_PORT}",
                "latency_ms": elapsed_ms,
                "error": type(exc).__name__,
                "probe": "TCP handshake only; no application data sent",
            }
        finally:
            if connection is not None:
                try:
                    connection.close()
                except Exception:
                    pass
