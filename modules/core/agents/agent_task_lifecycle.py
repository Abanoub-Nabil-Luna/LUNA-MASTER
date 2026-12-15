"""Privacy-preserving task lifecycle with an optional append-only SQLite journal.

Only operational metadata is persisted: task id, mode, phase and counters.
Prompts, tool arguments, screenshots, UI text and raw progress messages are
never accepted by this API or written to disk.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from time import monotonic
from typing import Any
import hashlib
import json
import re
import sqlite3

from modules.foundation.path_safety import ensure_safe_sqlite_path, path_lock


_ACTIVE = {"planning", "awaiting_approval", "running", "verifying"}
_TERMINAL = {"completed", "failed", "cancelled", "blocked", "interrupted"}
_TRANSITIONS = {
    "planning": {"awaiting_approval", "running", "verifying", "completed", "failed", "cancelled", "blocked"},
    "awaiting_approval": {"running", "blocked", "cancelled", "failed"},
    "running": {"awaiting_approval", "verifying", "completed", "failed", "cancelled", "blocked"},
    "verifying": {"running", "awaiting_approval", "completed", "failed", "cancelled", "blocked"},
}
_LABELS = {
    "planning": "بيجهّز المهمة",
    "awaiting_approval": "مستني موافقتك",
    "running": "بينفّذ المهمة",
    "verifying": "بيراجع النتيجة",
    "completed": "المهمة اكتملت",
    "failed": "المهمة فشلت",
    "cancelled": "المهمة اتلغت",
    "blocked": "المهمة اتوقفت",
    "interrupted": "المهمة توقفت بسبب انقطاع التطبيق",
}
_MODES = {"tools": "وكيل الأدوات", "computer": "وكيل الكمبيوتر", "other": "وكيل VEIO"}
_TONES = {
    "planning": "warning", "awaiting_approval": "warning", "running": "online",
    "verifying": "warning", "completed": "online", "failed": "danger",
    "cancelled": "neutral", "blocked": "warning", "interrupted": "warning",
}


@dataclass
class _TaskRecord:
    task_id: int
    mode: str
    phase: str
    progress_events: int = 0
    approval_requests: int = 0
    verification: str = "not_reported"
    screen_evidence: bool = False
    error_type: str = ""
    updated_at: float = 0.0


class AgentTaskLifecycle:
    """Thread-safe task state; optionally persists a hash-chained metadata journal."""

    def __init__(self, max_history: int = 12, store_path: str | Path | None = None):
        self._lock = RLock()
        self._max_history = max(2, min(50, int(max_history)))
        self._next_id = 1
        self._tasks: dict[int, _TaskRecord] = {}
        self._db: sqlite3.Connection | None = None
        self._integrity_ok = True
        self._event_count = 0
        if store_path is not None:
            self._open_store(Path(store_path))
            self._restore()
            self._recover_interrupted()

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="microseconds")

    def _open_store(self, path: Path) -> None:
        path = Path(path).expanduser()
        # Serialize initialization with other VEIO processes and reject links
        # for the database plus SQLite's WAL/SHM/rollback-journal sidecars.
        with path_lock(path):
            ensure_safe_sqlite_path(path)
            path.parent.mkdir(parents=True, exist_ok=True)
            ensure_safe_sqlite_path(path)
            db = sqlite3.connect(str(path), timeout=10, check_same_thread=False)
            try:
                ensure_safe_sqlite_path(path)
                db.execute("PRAGMA journal_mode=WAL")
                ensure_safe_sqlite_path(path)
                db.execute("PRAGMA synchronous=FULL")
                db.execute("PRAGMA foreign_keys=ON")
                db.execute("PRAGMA busy_timeout=10000")
                db.execute("""
                    CREATE TABLE IF NOT EXISTS agent_task_events (
                        seq INTEGER PRIMARY KEY AUTOINCREMENT,
                        task_id INTEGER NOT NULL,
                        event_type TEXT NOT NULL,
                        occurred_at TEXT NOT NULL,
                        payload_json TEXT NOT NULL,
                        previous_hash TEXT NOT NULL,
                        event_hash TEXT NOT NULL
                    )
                """)
                db.execute("CREATE INDEX IF NOT EXISTS idx_agent_task_events_task ON agent_task_events(task_id, seq)")
                db.executescript("""
                    CREATE TRIGGER IF NOT EXISTS agent_task_events_no_update
                    BEFORE UPDATE ON agent_task_events
                    BEGIN SELECT RAISE(ABORT, 'agent task journal is append-only'); END;
                    CREATE TRIGGER IF NOT EXISTS agent_task_events_no_delete
                    BEFORE DELETE ON agent_task_events
                    BEGIN SELECT RAISE(ABORT, 'agent task journal is append-only'); END;
                """)
                ensure_safe_sqlite_path(path)
                db.commit()
            except Exception:
                db.close()
                raise
            self._db = db

    @staticmethod
    def _canonical(payload: dict[str, Any]) -> str:
        return json.dumps(payload, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False)

    @staticmethod
    def _hash(seq: int, task_id: int, event_type: str, occurred_at: str,
              payload_json: str, previous_hash: str) -> str:
        material = "\0".join((str(seq), str(task_id), event_type, occurred_at,
                              previous_hash, payload_json))
        return hashlib.sha256(material.encode("utf-8")).hexdigest()

    def _persist(self, record: _TaskRecord, event_type: str) -> None:
        if self._db is None or not self._integrity_ok:
            return
        payload = asdict(record)
        payload.pop("updated_at", None)  # monotonic time is process-local.
        payload["schema_version"] = 1
        payload_json = self._canonical(payload)
        occurred_at = self._now()
        try:
            last = self._db.execute(
                "SELECT seq, event_hash FROM agent_task_events ORDER BY seq DESC LIMIT 1"
            ).fetchone()
            seq = int(last[0]) + 1 if last else 1
            previous_hash = str(last[1]) if last else "0" * 64
            digest = self._hash(seq, record.task_id, event_type, occurred_at,
                                payload_json, previous_hash)
            self._db.execute(
                "INSERT INTO agent_task_events(task_id,event_type,occurred_at,payload_json,previous_hash,event_hash) "
                "VALUES(?,?,?,?,?,?)",
                (record.task_id, event_type, occurred_at, payload_json, previous_hash, digest),
            )
            self._db.commit()
            self._event_count += 1
        except sqlite3.Error:
            self._integrity_ok = False

    @staticmethod
    def _from_payload(payload: dict[str, Any]) -> _TaskRecord:
        allowed = {
            "task_id", "mode", "phase", "progress_events", "approval_requests",
            "verification", "screen_evidence", "error_type",
        }
        if payload.get("schema_version") != 1 or set(payload) - (allowed | {"schema_version"}):
            raise ValueError("unsupported task journal payload")
        mode = str(payload["mode"])
        phase = str(payload["phase"])
        if mode not in {"tools", "computer", "other"} or phase not in _ACTIVE | _TERMINAL:
            raise ValueError("invalid task journal state")
        return _TaskRecord(
            task_id=int(payload["task_id"]),
            mode=mode,
            phase=phase,
            progress_events=max(0, int(payload["progress_events"])),
            approval_requests=max(0, int(payload["approval_requests"])),
            verification=str(payload["verification"]),
            screen_evidence=bool(payload["screen_evidence"]),
            error_type=re.sub(r"[^A-Za-z0-9_.-]", "", str(payload["error_type"]))[:48],
            updated_at=monotonic(),
        )

    def _restore(self) -> None:
        assert self._db is not None
        previous = "0" * 64
        latest: dict[int, _TaskRecord] = {}
        valid = 0
        rows = self._db.execute(
            "SELECT seq,task_id,event_type,occurred_at,payload_json,previous_hash,event_hash "
            "FROM agent_task_events ORDER BY seq"
        )
        for seq, task_id, kind, at, payload_json, stored_previous, stored_hash in rows:
            expected = self._hash(int(seq), int(task_id), str(kind), str(at),
                                  str(payload_json), previous)
            if str(stored_previous) != previous or str(stored_hash) != expected:
                self._integrity_ok = False
                break
            try:
                record = self._from_payload(json.loads(payload_json))
            except (ValueError, TypeError, KeyError, json.JSONDecodeError):
                self._integrity_ok = False
                break
            latest[record.task_id] = record
            previous = str(stored_hash)
            valid += 1
        self._event_count = valid
        self._next_id = max(latest, default=0) + 1
        ordered = sorted(latest.values(), key=lambda item: item.task_id)
        self._tasks = {item.task_id: item for item in ordered[-self._max_history:]}

    def _recover_interrupted(self) -> None:
        for record in list(self._tasks.values()):
            if record.phase in _ACTIVE:
                record.phase = "interrupted"
                record.updated_at = monotonic()
                self._persist(record, "task.interrupted")

    @staticmethod
    def _mode(value: Any) -> str:
        value = str(value or "").strip().lower()
        return value if value in {"tools", "computer"} else "other"

    def begin(self, mode: str = "other") -> int:
        with self._lock:
            task_id = self._next_id
            self._next_id += 1
            record = _TaskRecord(task_id, self._mode(mode), "planning", updated_at=monotonic())
            self._tasks[task_id] = record
            self._persist(record, "task.started")
            self._prune()
            return task_id

    def _prune(self) -> None:
        while len(self._tasks) > self._max_history:
            old = next((key for key, rec in self._tasks.items() if rec.phase in _TERMINAL), None)
            if old is None:
                return
            self._tasks.pop(old, None)

    def _active(self, task_id: int) -> _TaskRecord | None:
        record = self._tasks.get(int(task_id))
        return record if record is not None and record.phase in _ACTIVE else None

    @staticmethod
    def _transition(record: _TaskRecord, phase: str) -> bool:
        if phase == record.phase:
            record.updated_at = monotonic()
            return True
        if phase not in _TRANSITIONS.get(record.phase, set()):
            return False
        record.phase = phase
        record.updated_at = monotonic()
        return True

    def record_progress(self, task_id: int) -> bool:
        with self._lock:
            rec = self._active(task_id)
            if rec is None:
                return False
            if rec.phase in {"planning", "verifying"}:
                self._transition(rec, "running")
            rec.progress_events += 1
            rec.updated_at = monotonic()
            self._persist(rec, "task.progress")
            return True

    def request_approval(self, task_id: int) -> bool:
        with self._lock:
            rec = self._active(task_id)
            if rec is None or not self._transition(rec, "awaiting_approval"):
                return False
            rec.approval_requests += 1
            self._persist(rec, "task.approval_requested")
            return True

    def answer_approval(self, task_id: int, approved: bool) -> bool:
        with self._lock:
            rec = self._active(task_id)
            if rec is None or not self._transition(rec, "running" if approved else "blocked"):
                return False
            self._persist(rec, "task.approval_answered")
            return True

    def begin_verification(self, task_id: int) -> bool:
        with self._lock:
            rec = self._active(task_id)
            if rec is None or not self._transition(rec, "verifying"):
                return False
            self._persist(rec, "task.verification_started")
            return True

    def complete(self, task_id: int, verified: bool | None = None,
                 screen_evidence: bool = False) -> bool:
        with self._lock:
            rec = self._active(task_id)
            if rec is None or not self._transition(rec, "completed"):
                return False
            rec.verification = "verified" if verified is True else (
                "needs_review" if verified is False else "not_reported"
            )
            rec.screen_evidence = bool(screen_evidence)
            self._persist(rec, "task.completed")
            return True

    def block(self, task_id: int) -> bool:
        with self._lock:
            rec = self._active(task_id)
            if rec is None or not self._transition(rec, "blocked"):
                return False
            self._persist(rec, "task.blocked")
            return True

    def fail(self, task_id: int, error_type: str = "Error") -> bool:
        with self._lock:
            rec = self._active(task_id)
            if rec is None or not self._transition(rec, "failed"):
                return False
            token = str(error_type or "Error").split(":", 1)[0]
            rec.error_type = re.sub(r"[^A-Za-z0-9_.-]", "", token)[:48] or "Error"
            self._persist(rec, "task.failed")
            return True

    def cancel(self, task_id: int) -> bool:
        with self._lock:
            rec = self._active(task_id)
            if rec is None or not self._transition(rec, "cancelled"):
                return False
            self._persist(rec, "task.cancelled")
            return True

    def cancel_if_active(self, task_id: int) -> bool:
        return self.cancel(task_id)

    def cancel_all(self) -> int:
        with self._lock:
            total = 0
            for rec in self._tasks.values():
                if rec.phase in _ACTIVE and self._transition(rec, "cancelled"):
                    self._persist(rec, "task.cancelled")
                    total += 1
            return total

    def events(self, task_id: int | None = None, limit: int = 100) -> list[dict[str, Any]]:
        with self._lock:
            if self._db is None:
                return []
            limit = max(1, min(int(limit), 1000))
            if task_id is None:
                rows = self._db.execute(
                    "SELECT seq,task_id,event_type,occurred_at,payload_json,event_hash "
                    "FROM agent_task_events ORDER BY seq DESC LIMIT ?", (limit,)
                ).fetchall()
            else:
                rows = self._db.execute(
                    "SELECT seq,task_id,event_type,occurred_at,payload_json,event_hash "
                    "FROM agent_task_events WHERE task_id=? ORDER BY seq DESC LIMIT ?",
                    (int(task_id), limit),
                ).fetchall()
            return [
                {"seq": int(seq), "task_id": int(tid), "event": str(kind),
                 "occurred_at": str(at), "state": json.loads(payload), "hash": str(digest)}
                for seq, tid, kind, at, payload, digest in reversed(rows)
            ]

    def integrity_report(self) -> dict[str, Any]:
        with self._lock:
            return {"ok": bool(self._integrity_ok), "events": int(self._event_count),
                    "persistent": self._db is not None}

    def panel_status(self) -> dict[str, Any]:
        with self._lock:
            if not self._tasks:
                return {"value": "جاهز", "detail": "لا توجد مهمة وكيل مسجلة حاليًا.",
                        "tone": "neutral", "active_count": 0}
            active = [rec for rec in self._tasks.values() if rec.phase in _ACTIVE]
            rec = max(active or list(self._tasks.values()), key=lambda item: item.updated_at)
            details = [
                _MODES[rec.mode], f"تحديثات: {rec.progress_events}",
                f"طلبات موافقة: {rec.approval_requests}",
            ]
            if rec.phase == "completed":
                if rec.screen_evidence:
                    details.append("الأفاتار أبلغ عن دليل مرئي؛ لم يُجرَ تحقق مستقل")
                else:
                    details.append({
                        "verified": "المراجعة الداخلية نجحت",
                        "needs_review": "المراجعة الداخلية رصدت ملاحظات",
                    }.get(rec.verification, "لا يوجد تقرير تحقق مستقل"))
            elif rec.phase == "failed" and rec.error_type:
                details.append(f"نوع الخطأ: {rec.error_type}")
            if len(active) > 1:
                details.append(f"مهام نشطة: {len(active)}")
            return {
                "value": f"{len(active)} مهام نشطة" if len(active) > 1 else _LABELS[rec.phase],
                "detail": " · ".join(details)[:220],
                "tone": _TONES[rec.phase],
                "active_count": len(active),
            }

    def close(self) -> None:
        with self._lock:
            if self._db is not None:
                self._db.close()
                self._db = None


def compose_computer_agent_fail_reason(outcome: object) -> str:
    """سبب فشل موحد من نتيجة حلقة التحقق — يمرّ بعقمة fail() كما هو.

    يصل النتيجة المنظمة من حلقة الوكيل (exec_errors/last_error_type) إلى سجل
    المهمة دون أي محتوى حساس: عدد أخطاء التنفيذ ونوع الاستثناء الأخير فقط.
    """
    if not isinstance(outcome, dict):
        return "ComputerAgentOutcomeMissing"
    try:
        exec_errors = int(outcome.get("exec_errors") or 0)
    except (TypeError, ValueError, OverflowError):
        exec_errors = 0
    if exec_errors <= 0:
        return "ComputerAgentIncomplete"
    last = re.sub(r"[^A-Za-z0-9_.-]", "", str(outcome.get("last_error_type") or "")) or "Unknown"
    return "ComputerAgentIncomplete.x" + str(exec_errors) + "." + last


__all__ = ["AgentTaskLifecycle", "compose_computer_agent_fail_reason"]
