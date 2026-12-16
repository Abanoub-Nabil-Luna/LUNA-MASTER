"""Owner-fenced in-process background jobs for VEIO agents.

The registry owns identity, lifecycle, output retention and cancellation requests.
Producers own the actual work and must cooperate with the cancellation Event.
No producer receives implicit permissions: sensitive work must pass VEIO's
existing central approval gate before the job is registered.

Persistence (closeout plan, phase 3): an optional SQLite JobStore records job
state so a restart can tell the owner what was interrupted. Recovery is
explicit and safe by default: nothing is re-executed automatically — only
producers that declared themselves ``resumable`` with an ``idempotency_key``
can be resumed, and only by an explicit owner-scoped ``resume()`` call that
re-admits the work through the same gates. The store mirrors the hash-chained
store pattern of AgentTaskLifecycle and is best-effort: a store failure
disables persistence without ever breaking a running job.
"""
from __future__ import annotations

from collections import deque
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from threading import Condition, Event, Lock, RLock
from typing import Any, Callable
import heapq
import itertools
import json
import re
import sqlite3
import uuid

from modules.foundation.path_safety import ensure_safe_sqlite_path, path_lock


ACTIVE_STATES = {"queued", "running", "stopping"}
TERMINAL_STATES = {"completed", "killed", "failed"}
INTERRUPTED_STATE = "interrupted"
PERSISTED_ACTIVE_STATES = ACTIVE_STATES  # states a restart must not trust
_JOB_KIND = re.compile(r"^[a-z][a-z0-9_-]{0,23}$")
_JOB_ID = re.compile(r"^[a-z][a-z0-9_-]{0,23}-[0-9a-f]{16}$")
_STREAMS = {"stdout", "stderr", "log"}
_MAX_CHECKPOINT_BYTES = 4 * 1024
_MAX_PARAMS_BYTES = 4 * 1024
_MAX_IDEMPOTENCY_CHARS = 128
_PRIORITY_MIN = 0
_PRIORITY_MAX = 9


class AgentJobError(RuntimeError):
    """A background job request failed validation, ownership or admission."""

    def __init__(self, message: str, code: str = "JOB_ERROR"):
        super().__init__(message)
        self.code = code


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


@dataclass(frozen=True)
class JobResult:
    """Optional explicit producer outcome; execution can finish with a failed job."""

    result: str = ""
    status: str = "completed"
    detail: str = ""


@dataclass
class _Chunk:
    offset: int
    end: int
    stream: str
    text: str


@dataclass
class _JobRecord:
    job_id: str
    kind: str
    label: str
    owner: str
    status: str = "queued"
    progress: str = ""
    detail: str = ""
    created_at: str = field(default_factory=_now)
    started_at: str = ""
    finished_at: str = ""
    updated_at: str = field(default_factory=_now)
    next_offset: int = 0
    read_offset: int = 0
    retained_bytes: int = 0
    chunks: deque[_Chunk] = field(default_factory=deque)
    result: str = ""
    result_delivered: bool = False
    error_type: str = ""
    cancel_event: Event = field(default_factory=Event)
    kill_requested: bool = False
    settled_event: Event = field(default_factory=Event)
    future: Future | None = None
    resumable: bool = False
    idempotency_key: str = ""
    wake_on_complete: bool = False
    checkpoint: dict[str, Any] = field(default_factory=dict)
    params: dict[str, Any] = field(default_factory=dict)
    resume_count: int = 0
    priority: int = 0
    runner: Callable[[JobHandle, Event], Any] | None = None


class JobStore:
    """Best-effort SQLite persistence for background job records.

    Mirrors the append-event pattern of AgentTaskLifecycle: state changes are
    recorded with timestamps and the store is opened fail-closed. The registry
    treats every store failure as "persistence disabled" — a job must never
    fail because its history could not be written.
    """

    def __init__(self, path: str | Path):
        self.path = Path(path).expanduser()
        self._lock = RLock()
        self._db: sqlite3.Connection | None = None
        db = None
        try:
            # The database and SQLite sidecars must remain under a normal path.
            with path_lock(self.path):
                ensure_safe_sqlite_path(self.path)
                self.path.parent.mkdir(parents=True, exist_ok=True)
                ensure_safe_sqlite_path(self.path)
                db = sqlite3.connect(str(self.path), timeout=10, check_same_thread=False)
                try:
                    ensure_safe_sqlite_path(self.path)
                    db.execute("PRAGMA journal_mode=WAL")
                    ensure_safe_sqlite_path(self.path)
                    db.execute("PRAGMA synchronous=FULL")
                    db.execute("PRAGMA busy_timeout=10000")
                    db.execute("""
                        CREATE TABLE IF NOT EXISTS agent_jobs (
                            job_id TEXT PRIMARY KEY,
                            kind TEXT NOT NULL,
                            label TEXT NOT NULL,
                            owner TEXT NOT NULL,
                            status TEXT NOT NULL,
                            progress TEXT DEFAULT '',
                            detail TEXT DEFAULT '',
                            error_type TEXT DEFAULT '',
                            result TEXT DEFAULT '',
                            resumable INTEGER DEFAULT 0,
                            idempotency_key TEXT DEFAULT '',
                            wake_on_complete INTEGER DEFAULT 0,
                            checkpoint_json TEXT DEFAULT '',
                            params_json TEXT DEFAULT '',
                            resume_count INTEGER DEFAULT 0,
                            created_at TEXT,
                            started_at TEXT,
                            finished_at TEXT,
                            updated_at TEXT
                        )
                    """)
                    db.execute("CREATE INDEX IF NOT EXISTS idx_agent_jobs_owner ON agent_jobs(owner, updated_at)")
                    db.execute("CREATE INDEX IF NOT EXISTS idx_agent_jobs_status ON agent_jobs(status)")
                    ensure_safe_sqlite_path(self.path)
                    db.commit()
                except Exception:
                    db.close()
                    raise
                self._db = db
        except (sqlite3.Error, OSError):
            if db is not None:
                try:
                    db.close()
                except sqlite3.Error:
                    pass
            self._db = None

    @property
    def available(self) -> bool:
        with self._lock:
            return self._db is not None

    def upsert(self, fields: dict[str, Any]) -> bool:
        with self._lock:
            if self._db is None:
                return False
            try:
                self._db.execute(
                    """
                    INSERT INTO agent_jobs(
                        job_id, kind, label, owner, status, progress, detail, error_type,
                        result, resumable, idempotency_key, wake_on_complete,
                        checkpoint_json, params_json, resume_count,
                        created_at, started_at, finished_at, updated_at
                    ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    ON CONFLICT(job_id) DO UPDATE SET
                        status=excluded.status, progress=excluded.progress,
                        detail=excluded.detail, error_type=excluded.error_type,
                        result=excluded.result, checkpoint_json=excluded.checkpoint_json,
                        params_json=excluded.params_json, resume_count=excluded.resume_count,
                        started_at=excluded.started_at, finished_at=excluded.finished_at,
                        updated_at=excluded.updated_at
                    """,
                    (
                        str(fields["job_id"]), str(fields["kind"]), str(fields["label"]),
                        str(fields["owner"]), str(fields["status"]),
                        str(fields.get("progress", "")), str(fields.get("detail", "")),
                        str(fields.get("error_type", "")), str(fields.get("result", "")),
                        1 if fields.get("resumable") else 0,
                        str(fields.get("idempotency_key", "")),
                        1 if fields.get("wake_on_complete") else 0,
                        json.dumps(fields.get("checkpoint") or {}, ensure_ascii=False, sort_keys=True),
                        json.dumps(fields.get("params") or {}, ensure_ascii=False, sort_keys=True),
                        int(fields.get("resume_count", 0)),
                        str(fields.get("created_at", "")), str(fields.get("started_at", "")),
                        str(fields.get("finished_at", "")), str(fields.get("updated_at", "")),
                    ),
                )
                self._db.commit()
                return True
            except (sqlite3.Error, KeyError, TypeError, ValueError):
                try:
                    self._db.rollback()
                except sqlite3.Error:
                    pass
                return False

    def get(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            if self._db is None:
                return None
            try:
                row = self._db.execute(
                    "SELECT job_id,kind,label,owner,status,progress,detail,error_type,result,"
                    "resumable,idempotency_key,wake_on_complete,checkpoint_json,params_json,"
                    "resume_count,created_at,started_at,finished_at,updated_at "
                    "FROM agent_jobs WHERE job_id=?",
                    (str(job_id),),
                ).fetchone()
            except sqlite3.Error:
                return None
        return self._row(row)

    def load_status(self, status: str, owner: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        with self._lock:
            if self._db is None:
                return []
            limit = max(1, min(int(limit), 200))
            try:
                if owner is None:
                    rows = self._db.execute(
                        "SELECT job_id,kind,label,owner,status,progress,detail,error_type,result,"
                        "resumable,idempotency_key,wake_on_complete,checkpoint_json,params_json,"
                        "resume_count,created_at,started_at,finished_at,updated_at "
                        "FROM agent_jobs WHERE status=? ORDER BY updated_at DESC LIMIT ?",
                        (str(status), limit),
                    ).fetchall()
                else:
                    rows = self._db.execute(
                        "SELECT job_id,kind,label,owner,status,progress,detail,error_type,result,"
                        "resumable,idempotency_key,wake_on_complete,checkpoint_json,params_json,"
                        "resume_count,created_at,started_at,finished_at,updated_at "
                        "FROM agent_jobs WHERE status=? AND owner=? ORDER BY updated_at DESC LIMIT ?",
                        (str(status), str(owner), limit),
                    ).fetchall()
            except sqlite3.Error:
                return []
        return [item for item in (self._row(row) for row in rows) if item is not None]

    def _row(self, row: tuple | None) -> dict[str, Any] | None:
        if row is None:
            return None
        try:
            checkpoint = json.loads(row[12] or "{}")
            params = json.loads(row[13] or "{}")
        except (TypeError, ValueError):
            checkpoint, params = {}, {}
        if not isinstance(checkpoint, dict):
            checkpoint = {}
        if not isinstance(params, dict):
            params = {}
        return {
            "job_id": str(row[0]), "kind": str(row[1]), "label": str(row[2]),
            "owner": str(row[3]), "status": str(row[4]), "progress": str(row[5]),
            "detail": str(row[6]), "error_type": str(row[7]), "result": str(row[8]),
            "resumable": bool(row[9]), "idempotency_key": str(row[10]),
            "wake_on_complete": bool(row[11]), "checkpoint": checkpoint,
            "params": params, "resume_count": int(row[14] or 0),
            "created_at": str(row[15]), "started_at": str(row[16]),
            "finished_at": str(row[17]), "updated_at": str(row[18]),
        }

    def close(self) -> None:
        with self._lock:
            if self._db is not None:
                try:
                    self._db.close()
                except sqlite3.Error:
                    pass
                self._db = None


class JobHandle:
    """Narrow producer handle for appending output, progress and checking cancellation."""

    def __init__(self, registry: "AgentJobRegistry", job_id: str):
        self._registry = registry
        self.id = job_id

    def append(self, text: Any, stream: str = "stdout") -> None:
        self._registry._append(self.id, str(text), stream)

    def update_progress(self, value: Any) -> None:
        self._registry._progress(self.id, str(value))

    def checkpoint(self, data: dict[str, Any]) -> None:
        """Declare resumable progress; replaces the previous checkpoint atomically."""
        self._registry._checkpoint(self.id, data)

    @property
    def previous_checkpoint(self) -> dict[str, Any]:
        """Checkpoint carried from the interrupted run this job was resumed from."""
        return self._registry._checkpoint_value(self.id)

    @property
    def idempotency_key(self) -> str:
        """Stable key the producer can use to dedupe side effects after a resume."""
        return self._registry._idempotency_value(self.id)

    @property
    def cancelled(self) -> bool:
        return self._registry._cancelled(self.id)

    def raise_if_cancelled(self) -> None:
        if self.cancelled:
            raise AgentJobError("The job was cancelled.", "JOB_CANCELLED")


class JobEventJournal:
    """سجل أحداث المهام (JSONL append-only) لاستمرار الحالة بعد التعطل.

    مستقل عن JobStore وأسبق منه: يُكتب best-effort في كل تغيير حالة، ودورانه
    يحتفظ بالنصف الأحدث عند تجاوز الحد. الاسترجاع منه عرض حالة فقط — لا إعادة
    تنفيذ أبدًا (نفس سياسة recover الصارمة). الأسطر المبتورة من تعطل وسط
    الكتابة تُتخطى بأمان.
    """

    def __init__(self, path: str | Path, *, max_bytes: int = 2_000_000):
        self.path = Path(path)
        self.max_bytes = max(64_000, int(max_bytes))
        self._lock = Lock()

    def append(self, event: dict[str, Any]) -> None:
        with self._lock:
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                if self.path.exists() and self.path.stat().st_size > self.max_bytes:
                    self._rotate_locked()
                with self.path.open('a', encoding='utf-8') as fh:
                    fh.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + '\n')
            except OSError:
                pass  # السجل best-effort — لا يوقف المهام أبدًا

    def _rotate_locked(self) -> None:
        try:
            lines = self.path.read_text(encoding='utf-8', errors='replace').splitlines()
            keep = lines[max(0, len(lines) // 2):]
            tmp = self.path.with_suffix('.jsonl.tmp')
            tmp.write_text('\n'.join(keep) + ('\n' if keep else ''), encoding='utf-8')
            tmp.replace(self.path)
        except OSError:
            pass

    def read_events(self, job_id: str | None = None) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        try:
            raw = self.path.read_text(encoding='utf-8', errors='replace')
        except OSError:
            return out
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue  # سطر مبتور — يُتخطى
            if not isinstance(item, dict):
                continue
            if job_id is None or str(item.get('job_id', '')) == str(job_id):
                out.append(item)
        return out

    def rebuild_state(self, job_id: str | None = None) -> dict[str, dict[str, Any]]:
        """آخر حدث معروف لكل مهمة (أو لمهمة واحدة) — صورة الحالة بعد التعطل."""
        latest: dict[str, dict[str, Any]] = {}
        for item in self.read_events(job_id):
            jid = str(item.get('job_id', ''))
            if not jid:
                continue
            previous = latest.get(jid)
            if previous is None or str(item.get('ts', '')) >= str(previous.get('ts', '')):
                latest[jid] = item
        if job_id is None:
            return latest
        return {str(job_id): latest[str(job_id)]} if str(job_id) in latest else {}


class AgentJobRegistry:
    """Thread-safe in-process job registry with per-owner admission and output rings."""

    def __init__(
        self,
        *,
        max_workers: int = 4,
        max_concurrent_per_owner: int = 4,
        max_jobs: int = 100,
        retain_bytes: int = 256 * 1024,
        max_result_chars: int = 12_000,
        store: JobStore | None = None,
        journal: JobEventJournal | None = None,
    ):
        self.max_workers = max(1, min(int(max_workers), 16))
        self.max_concurrent_per_owner = max(1, min(int(max_concurrent_per_owner), 32))
        self.max_jobs = max(10, min(int(max_jobs), 2_000))
        self.retain_bytes = max(4_096, min(int(retain_bytes), 4 * 1024 * 1024))
        self.max_result_chars = max(256, min(int(max_result_chars), 64_000))
        self._lock = RLock()
        self._condition = Condition(self._lock)
        self._executor = ThreadPoolExecutor(
            max_workers=self.max_workers,
            thread_name_prefix="veio-agent-job",
        )
        self._jobs: dict[str, _JobRecord] = {}
        self._order: deque[str] = deque()
        self._pending: list[tuple[int, int, str]] = []
        self._pending_seq = itertools.count()
        self._inflight = 0
        self._listeners: list[Callable[[dict[str, Any]], None]] = []
        self._closed = False
        self._draining = False
        self._store: JobStore | None = store if isinstance(store, JobStore) else None
        self._journal = journal if isinstance(journal, JobEventJournal) else None

    def subscribe(self, callback: Callable[[dict[str, Any]], None]) -> Callable[[], None]:
        """Subscribe to owner-scoped lifecycle notices; payloads never contain job output."""
        if not callable(callback):
            raise TypeError("job event listener must be callable")
        with self._lock:
            self._listeners.append(callback)
        disposed = False

        def dispose() -> None:
            nonlocal disposed
            if disposed:
                return
            disposed = True
            with self._lock:
                if callback in self._listeners:
                    self._listeners.remove(callback)

        return dispose

    @staticmethod
    def _settled_notice(record: _JobRecord) -> dict[str, Any]:
        # Do not include labels, output, result, errors or cancellation reasons.
        notice: dict[str, Any] = {
            "event": "job.settled",
            "job_id": record.job_id,
            "owner": record.owner,
            "kind": record.kind,
            "status": record.status,
        }
        if record.wake_on_complete and record.status == "completed":
            notice["wake"] = True
        return notice

    def _emit_notice(self, payload: dict[str, Any]) -> None:
        with self._lock:
            listeners = list(self._listeners)
        for listener in listeners:
            try:
                listener(dict(payload))
            except Exception:
                # UI observers must never change a producer's completion outcome.
                continue

    def recovery_report(self) -> dict[str, Any]:
        """آخر حالة معروفة للمهام من سجل الأحداث — عرض فقط بلا إعادة تنفيذ."""
        journal = getattr(self, "_journal", None)
        if journal is None:
            return {"journal": None, "jobs": {}}
        return {"journal": str(getattr(journal, "path", "")), "jobs": journal.rebuild_state()}

    def _persist(self, record: _JobRecord, *, status: str | None = None,
                 detail: str | None = None) -> None:
        """Best-effort store write; a failed write disables persistence, never the job."""
        journal = getattr(self, "_journal", None)
        if journal is not None:
            try:
                journal.append({
                    "ts": _now(), "event": "state",
                    "job_id": record.job_id, "kind": record.kind, "label": record.label,
                    "owner": record.owner, "status": status or record.status,
                    "detail": detail if detail is not None else record.detail,
                    "resumable": record.resumable, "idempotency_key": record.idempotency_key,
                    "resume_count": record.resume_count,
                })
            except Exception:
                pass  # السجل best-effort — لا يوقف المهام أبدًا
        store = self._store
        if store is None:
            return
        fields = {
            "job_id": record.job_id, "kind": record.kind, "label": record.label,
            "owner": record.owner, "status": status or record.status,
            "progress": record.progress, "detail": detail if detail is not None else record.detail,
            "error_type": record.error_type, "result": record.result,
            "resumable": record.resumable, "idempotency_key": record.idempotency_key,
            "wake_on_complete": record.wake_on_complete, "checkpoint": record.checkpoint,
            "params": record.params, "resume_count": record.resume_count,
            "created_at": record.created_at, "started_at": record.started_at,
            "finished_at": record.finished_at, "updated_at": _now(),
        }
        try:
            ok = store.upsert(fields)
        except Exception:
            ok = False
        if not ok:
            try:
                store.close()
            except Exception:
                pass
            self._store = None

    @staticmethod
    def _validate_owner(owner: Any) -> str:
        value = str(owner or "").strip()
        if not value or len(value) > 128:
            raise AgentJobError("A live chat-session owner is required.", "JOB_OWNER_REQUIRED")
        return value

    @staticmethod
    def _validate_id(job_id: Any) -> str:
        value = str(job_id or "").strip()
        if not _JOB_ID.fullmatch(value):
            raise AgentJobError("Invalid job ID.", "JOB_ID_INVALID")
        return value

    def _owned_locked(self, owner: str, job_id: str) -> _JobRecord:
        record = self._jobs.get(job_id)
        if record is None:
            raise AgentJobError("The job does not exist or has expired.", "JOB_NOT_FOUND")
        if record.owner != owner:
            raise AgentJobError("This job belongs to a different chat session.", "JOB_FOREIGN_OWNER")
        return record

    def start(
        self,
        kind: str,
        label: str,
        owner: str,
        runner: Callable[[JobHandle, Event], Any],
        *,
        resumable: bool = False,
        idempotency_key: str = "",
        wake_on_complete: bool = False,
        params: dict[str, Any] | None = None,
        priority: int = 0,
    ) -> str:
        """Register and start one producer after owner, capacity and service preflight."""
        kind = str(kind or "").strip().lower()
        label = str(label or "").strip()
        owner = self._validate_owner(owner)
        if not _JOB_KIND.fullmatch(kind):
            raise AgentJobError("Invalid job kind.", "JOB_KIND_INVALID")
        if not label or len(label) > 180:
            raise AgentJobError("Job label must contain 1-180 characters.", "JOB_LABEL_INVALID")
        if not callable(runner):
            raise AgentJobError("Job runner must be callable.", "JOB_RUNNER_INVALID")
        resumable = bool(resumable)
        idempotency_key = " ".join(str(idempotency_key or "").split())[:_MAX_IDEMPOTENCY_CHARS]
        if resumable and not idempotency_key:
            # A resumable job without an idempotency key could repeat side effects
            # after recovery; the contract refuses it instead of trusting the producer.
            raise AgentJobError(
                "A resumable job requires an idempotency key.",
                "JOB_IDEMPOTENCY_REQUIRED",
            )
        if params is None:
            params = {}
        if not isinstance(params, dict):
            raise AgentJobError("Job params must be an object.", "JOB_PARAMS_INVALID")
        try:
            encoded_params = json.dumps(params, ensure_ascii=False, sort_keys=True, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise AgentJobError("Job params must contain finite JSON data.", "JOB_PARAMS_INVALID") from exc
        if len(encoded_params.encode("utf-8")) > _MAX_PARAMS_BYTES:
            raise AgentJobError("Job params exceed the 4 KiB limit.", "JOB_PARAMS_INVALID")

        with self._condition:
            if self._closed:
                raise AgentJobError("Background job service is shutting down.", "JOB_SERVICE_CLOSED")
            active = sum(
                1 for item in self._jobs.values()
                if item.owner == owner and item.status in ACTIVE_STATES
            )
            if active >= self.max_concurrent_per_owner:
                raise AgentJobError(
                    f"Your session already has {active} active jobs; wait or stop one first.",
                    "JOB_LIMIT_REACHED",
                )
            self._prune_locked()
            if len(self._jobs) >= self.max_jobs:
                raise AgentJobError("The job history is full; terminal records must be collected first.",
                                    "JOB_HISTORY_FULL")

            job_id = f"{kind}-{uuid.uuid4().hex[:16]}"
            record = _JobRecord(
                job_id=job_id, kind=kind, label=label, owner=owner,
                resumable=resumable, idempotency_key=idempotency_key,
                wake_on_complete=bool(wake_on_complete), params=params,
            )
            try:
                record.priority = max(_PRIORITY_MIN, min(_PRIORITY_MAX, int(priority)))
            except (TypeError, ValueError):
                pass
            record.runner = runner
            self._jobs[job_id] = record
            self._order.append(job_id)
            self._persist(record, detail="Job registered.")
            heapq.heappush(self._pending, (-record.priority, next(self._pending_seq), job_id))
            self._dispatch_locked()
            self._condition.notify_all()
            return job_id

    def _run(self, job_id: str, runner: Callable[[JobHandle, Event], Any]) -> None:
        pre_start_notice = None
        with self._condition:
            record = self._jobs.get(job_id)
            if record is None or record.settled_event.is_set():
                return
            if record.cancel_event.is_set():
                self._settle_locked(record, "killed", "Cancelled before execution.")
                pre_start_notice = self._settled_notice(record)
            else:
                record.status = "running"
                record.started_at = _now()
                record.updated_at = record.started_at
                self._persist(record)
                self._condition.notify_all()
        if pre_start_notice is not None:
            self._emit_notice(pre_start_notice)
            return

        result = ""
        error_type = ""
        detail = "Work finished."
        requested_status = "completed"
        try:
            raw = runner(JobHandle(self, job_id), record.cancel_event)
            if isinstance(raw, JobResult):
                if raw.status not in {"completed", "failed"}:
                    raise AgentJobError("Producer returned an unsupported job outcome.")
                result = str(raw.result or "")[: self.max_result_chars]
                requested_status = raw.status
                detail = str(raw.detail or detail)[:240]
            elif raw is not None:
                result = str(raw)[: self.max_result_chars]
        except Exception as exc:
            error_type = type(exc).__name__[:80]
            detail = f"Producer failed ({error_type})."

        settled_notice = None
        with self._condition:
            current = self._jobs.get(job_id)
            if current is None or current.settled_event.is_set():
                return
            if self._closed:
                if not self._draining:
                    # Immediate shutdown already wrote the durable interrupted truth;
                    # a late producer must not overwrite it with a post-close outcome.
                    current.settled_event.set()
                    self._condition.notify_all()
                    return
            current.result = result
            current.error_type = error_type
            if current.kill_requested:
                self._settle_locked(current, "killed", "Cancellation requested; producer stopped.")
            elif error_type or requested_status == "failed":
                self._settle_locked(current, "failed", detail)
            else:
                self._settle_locked(current, "completed", detail)
            settled_notice = self._settled_notice(current)
            self._condition.notify_all()
        if settled_notice is not None:
            self._emit_notice(settled_notice)

    def _dispatch_locked(self) -> None:
        """Submit pending jobs to the executor in priority order while workers
        are free: higher priority first, equal priorities keep FIFO order.
        Pending (never-submitted) jobs keep a None future, so kill()/close()
        can cancel them before any thread touches the work."""
        while self._pending and self._inflight < self.max_workers and not self._closed:
            _, _, job_id = heapq.heappop(self._pending)
            record = self._jobs.get(job_id)
            if record is None or record.settled_event.is_set() or record.runner is None:
                continue
            try:
                record.future = self._executor.submit(
                    self._run, job_id, record.runner)
            except Exception:
                self._settle_locked(record, "failed", "The background worker could not be started.")
                continue
            self._inflight += 1

    def _settle_locked(self, record: _JobRecord, status: str, detail: str) -> None:
        was_inflight = record.future is not None
        if record.status in TERMINAL_STATES:
            return
        if status not in TERMINAL_STATES:
            raise AgentJobError("Invalid terminal status.")
        record.status = status
        record.detail = str(detail or "")[:240]
        record.progress = ""
        record.finished_at = _now()
        record.updated_at = record.finished_at
        record.settled_event.set()
        record.future = None
        if was_inflight:
            self._inflight = max(0, self._inflight - 1)
        self._persist(record)
        self._condition.notify_all()
        self._dispatch_locked()

    def _checkpoint(self, job_id: str, data: dict[str, Any]) -> None:
        """Producer-declared resumable progress; replaces the previous checkpoint."""
        if not isinstance(data, dict):
            raise AgentJobError("A checkpoint must be an object.", "JOB_CHECKPOINT_INVALID")
        try:
            encoded = json.dumps(data, ensure_ascii=False, sort_keys=True, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise AgentJobError("A checkpoint must contain finite JSON data.",
                                "JOB_CHECKPOINT_INVALID") from exc
        if len(encoded.encode("utf-8")) > _MAX_CHECKPOINT_BYTES:
            raise AgentJobError("A checkpoint exceeds the 4 KiB limit.", "JOB_CHECKPOINT_INVALID")
        with self._condition:
            record = self._jobs.get(job_id)
            if record is None or record.status in TERMINAL_STATES:
                return
            record.checkpoint = json.loads(encoded)
            record.updated_at = _now()
            self._persist(record)
            self._condition.notify_all()

    def _checkpoint_value(self, job_id: str) -> dict[str, Any]:
        with self._lock:
            record = self._jobs.get(job_id)
            return dict(record.checkpoint) if record is not None else {}

    def _idempotency_value(self, job_id: str) -> str:
        with self._lock:
            record = self._jobs.get(job_id)
            return record.idempotency_key if record is not None else ""

    def _append(self, job_id: str, text: str, stream: str) -> None:
        if stream not in _STREAMS:
            raise AgentJobError("Output stream must be stdout, stderr or log.", "JOB_STREAM_INVALID")
        if not text:
            return
        raw = text.encode("utf-8", errors="replace")
        with self._condition:
            record = self._jobs.get(job_id)
            if record is None or record.status in TERMINAL_STATES:
                return
            full_length = len(raw)
            start = record.next_offset
            record.next_offset += full_length
            if full_length > self.retain_bytes:
                raw = raw[-self.retain_bytes:]
                start = record.next_offset - len(raw)
            safe_text = raw.decode("utf-8", errors="ignore")
            if safe_text:
                chunk = _Chunk(start, record.next_offset, stream, safe_text)
                record.chunks.append(chunk)
                record.retained_bytes += len(raw)
            while record.retained_bytes > self.retain_bytes and record.chunks:
                removed = record.chunks.popleft()
                record.retained_bytes -= removed.end - removed.offset
            record.updated_at = _now()
            self._condition.notify_all()

    def _progress(self, job_id: str, value: str) -> None:
        clean = " ".join(str(value or "").split())[:160]
        with self._condition:
            record = self._jobs.get(job_id)
            if record is None or record.status in TERMINAL_STATES:
                return
            record.progress = clean
            record.updated_at = _now()
            self._condition.notify_all()

    def _cancelled(self, job_id: str) -> bool:
        with self._lock:
            record = self._jobs.get(job_id)
            return record is None or record.cancel_event.is_set()

    def get(self, owner: str, job_id: str) -> dict[str, Any]:
        owner = self._validate_owner(owner)
        job_id = self._validate_id(job_id)
        with self._lock:
            return self._view(self._owned_locked(owner, job_id))

    def list(self, owner: str, limit: int = 30) -> list[dict[str, Any]]:
        owner = self._validate_owner(owner)
        limit = max(1, min(int(limit), 100))
        with self._lock:
            rows = [
                self._view(self._jobs[job_id])
                for job_id in reversed(self._order)
                if job_id in self._jobs and self._jobs[job_id].owner == owner
            ]
        # Interrupted jobs survive only in the store after a restart; merge them
        # so the owner's agent can discover and resume them via job_list.
        store = self._store
        if store is not None:
            seen = {row["id"] for row in rows}
            for row in store.load_status(INTERRUPTED_STATE, owner=owner, limit=limit):
                if row["job_id"] in seen:
                    continue
                rows.append({
                    "id": row["job_id"], "kind": row["kind"], "label": row["label"],
                    "status": row["status"], "progress": "", "detail": row["detail"],
                    "created_at": row["created_at"], "started_at": row["started_at"],
                    "finished_at": row["finished_at"], "output_offset": 0,
                    "retained_bytes": 0, "error_type": row["error_type"],
                    "resumable": row["resumable"], "wake_on_complete": row["wake_on_complete"],
                    "checkpoint": row["checkpoint"], "resume_count": row["resume_count"],
                })
        return rows[:limit]

    def list_interrupted(self, owner: str, limit: int = 30) -> list[dict[str, Any]]:
        """Store-backed interrupted jobs for this owner, with resume metadata."""
        owner = self._validate_owner(owner)
        limit = max(1, min(int(limit), 100))
        store = self._store
        if store is None:
            return []
        rows = []
        for row in store.load_status(INTERRUPTED_STATE, owner=owner, limit=limit):
            rows.append({
                "id": row["job_id"], "kind": row["kind"], "label": row["label"],
                "status": row["status"], "detail": row["detail"],
                "error_type": row["error_type"], "resumable": row["resumable"],
                "idempotency_key": row["idempotency_key"],
                "wake_on_complete": row["wake_on_complete"],
                "checkpoint": row["checkpoint"], "params": row["params"],
                "resume_count": row["resume_count"],
                "created_at": row["created_at"], "finished_at": row["finished_at"],
            })
        return rows[:limit]

    def resume(
        self,
        owner: str,
        job_id: str,
        runner: Callable[[JobHandle, Event], Any],
    ) -> dict[str, Any]:
        """Explicitly re-run one interrupted, resumable job under the same owner.

        Nothing is resumed automatically: the caller re-admits the work through
        this method (and through whatever approval flow led to it). The previous
        checkpoint and idempotency key travel with the job so the producer can
        avoid repeating side effects; the registry itself guarantees nothing
        beyond keeping those values intact.
        """
        owner = self._validate_owner(owner)
        job_id = self._validate_id(job_id)
        if not callable(runner):
            raise AgentJobError("Job runner must be callable.", "JOB_RUNNER_INVALID")
        store = self._store
        if store is None:
            raise AgentJobError("Job persistence is unavailable; nothing can be resumed.",
                                "JOB_STORE_UNAVAILABLE")
        row = store.get(job_id)
        if row is None or row["owner"] != owner:
            raise AgentJobError("The job does not exist or has expired.", "JOB_NOT_FOUND")
        if row["status"] != INTERRUPTED_STATE:
            raise AgentJobError("Only interrupted jobs can be resumed.", "JOB_NOT_INTERRUPTED")
        if not row["resumable"]:
            # Never re-run a producer that did not declare itself safe to repeat.
            raise AgentJobError(
                "This job was not registered as resumable; its side effects cannot be "
                "verified as safe to repeat.",
                "JOB_NOT_RESUMABLE",
            )
        with self._condition:
            if self._closed:
                raise AgentJobError("Background job service is shutting down.", "JOB_SERVICE_CLOSED")
            existing = self._jobs.get(job_id)
            if existing is not None and existing.status in ACTIVE_STATES:
                raise AgentJobError("This job is already active.", "JOB_ALREADY_ACTIVE")
            self._prune_locked()
            record = _JobRecord(
                job_id=job_id, kind=row["kind"], label=row["label"], owner=owner,
                resumable=True, idempotency_key=row["idempotency_key"],
                wake_on_complete=row["wake_on_complete"],
                checkpoint=dict(row["checkpoint"]), params=dict(row["params"]),
                resume_count=int(row["resume_count"]) + 1,
            )
            self._jobs[job_id] = record
            if job_id not in self._order:
                self._order.append(job_id)
            self._persist(record, detail="Resumed after VEIO restart.")
            record.runner = runner
            heapq.heappush(self._pending, (-record.priority, next(self._pending_seq), job_id))
            self._dispatch_locked()
            self._condition.notify_all()
            return {"resumed": job_id, "resume_count": record.resume_count,
                    "checkpoint": dict(record.checkpoint)}

    def recover(self) -> dict[str, Any]:
        """After a restart: distrust persisted active states, mark them interrupted.

        No work is re-executed here by design — producers that may have performed
        side effects must never be silently restarted. Returns the counts the
        application can surface to the owner.
        """
        store = self._store
        if store is None:
            return {"store": False, "interrupted": 0, "resumable": 0}
        interrupted = 0
        resumable = 0
        for row in store.load_status("queued") + store.load_status("running") + store.load_status("stopping"):
            fields = dict(row)
            fields["status"] = INTERRUPTED_STATE
            fields["detail"] = "توقفت عند إغلاق VEIO السابق؛ نقاط التقدم محفوظة."
            if store.upsert(fields):
                interrupted += 1
                if row.get("resumable"):
                    resumable += 1
        return {"store": True, "interrupted": interrupted, "resumable": resumable}

    @staticmethod
    def _view(record: _JobRecord) -> dict[str, Any]:
        return {
            "id": record.job_id,
            "kind": record.kind,
            "label": record.label,
            "status": record.status,
            "progress": record.progress,
            "detail": record.detail,
            "created_at": record.created_at,
            "started_at": record.started_at,
            "finished_at": record.finished_at,
            "output_offset": record.next_offset,
            "retained_bytes": record.retained_bytes,
            "error_type": record.error_type,
            "resumable": record.resumable,
            "wake_on_complete": record.wake_on_complete,
            "checkpoint": dict(record.checkpoint),
            "resume_count": record.resume_count,
        }

    def read_output(
        self,
        owner: str,
        job_id: str,
        *,
        wait: bool = False,
        timeout_ms: int = 0,
        max_response_bytes: int = 24 * 1024,
    ) -> dict[str, Any]:
        """Read new output for the owner; waiting never cancels or consumes other observers."""
        owner = self._validate_owner(owner)
        job_id = self._validate_id(job_id)
        timeout_ms = max(0, min(int(timeout_ms), 60_000))
        max_response_bytes = max(1_024, min(int(max_response_bytes), 64 * 1024))
        with self._condition:
            record = self._owned_locked(owner, job_id)
            starting_offset = record.read_offset
            if wait and starting_offset >= record.next_offset and record.status in ACTIVE_STATES:
                self._condition.wait_for(
                    lambda: record.next_offset > starting_offset or record.status in TERMINAL_STATES,
                    timeout=timeout_ms / 1000.0,
                )

            record = self._owned_locked(owner, job_id)
            dropped = max(0, min(record.next_offset, record.chunks[0].offset if record.chunks else record.next_offset)
                          - record.read_offset)
            selected = [chunk for chunk in record.chunks if chunk.end > record.read_offset]
            stdout = "".join(chunk.text for chunk in selected if chunk.stream == "stdout")
            stderr = "".join(chunk.text for chunk in selected if chunk.stream == "stderr")
            logs = "".join(chunk.text for chunk in selected if chunk.stream == "log")
            combined_size = len(stdout.encode("utf-8")) + len(stderr.encode("utf-8")) + len(logs.encode("utf-8"))
            truncated = combined_size > max_response_bytes
            if truncated:
                remaining = max_response_bytes
                parts = []
                for stream_name, value in (("stdout", stdout), ("stderr", stderr), ("log", logs)):
                    raw = value.encode("utf-8")
                    if len(raw) > remaining:
                        raw = raw[-remaining:] if remaining else b""
                    shown = raw.decode("utf-8", errors="ignore")
                    parts.append((stream_name, shown))
                    remaining = max(0, remaining - len(raw))
                stdout, stderr, logs = (parts[0][1], parts[1][1], parts[2][1])
            record.read_offset = record.next_offset
            result = ""
            if record.status in TERMINAL_STATES and not record.result_delivered and record.result:
                result = record.result
                record.result_delivered = True
            return {
                "job": self._view(record),
                "stdout": stdout,
                "stderr": stderr,
                "log": logs,
                "dropped_bytes": dropped,
                "truncated": truncated,
                "result": result,
                "timed_out": bool(wait and record.status in ACTIVE_STATES and not stdout and not stderr and not logs),
            }

    def read_at(
        self,
        owner: str,
        job_id: str,
        offset: int = 0,
        limit_bytes: int = 16 * 1024,
    ) -> dict[str, Any]:
        """Non-consuming observer read at an absolute UTF-8 byte offset."""
        owner = self._validate_owner(owner)
        job_id = self._validate_id(job_id)
        offset = max(0, int(offset))
        limit_bytes = max(1_024, min(int(limit_bytes), 64 * 1024))
        with self._lock:
            record = self._owned_locked(owner, job_id)
            base = record.chunks[0].offset if record.chunks else record.next_offset
            dropped = max(0, base - offset)
            effective = max(offset, base)
            out: dict[str, str] = {name: "" for name in _STREAMS}
            used = 0
            for chunk in record.chunks:
                if chunk.end <= effective or used >= limit_bytes:
                    continue
                raw = chunk.text.encode("utf-8")
                if chunk.offset < effective:
                    raw = raw[max(0, effective - chunk.offset):]
                remaining = limit_bytes - used
                if len(raw) > remaining:
                    raw = raw[:remaining]
                piece = raw.decode("utf-8", errors="ignore")
                out[chunk.stream] += piece
                used += len(raw)
            return {
                "job": self._view(record),
                "stdout": out["stdout"],
                "stderr": out["stderr"],
                "log": out["log"],
                "next_offset": record.next_offset,
                "dropped_bytes": dropped,
            }

    def kill_owner(self, owner: str, reason: str = "User requested cancellation.") -> dict[str, Any]:
        """Cooperative batch cancellation: request every active job of one owner to stop.

        Same contract as kill(): running work settles only after it actually
        stops; queued work is removed before start. Each job's outcome is
        reported individually — partial failure of one kill never blocks the rest.
        """
        owner = self._validate_owner(owner)
        reason = " ".join(str(reason or "").split())[:160] or "User requested cancellation."
        with self._condition:
            targets = [
                item.job_id for item in self._jobs.values()
                if item.owner == owner and item.status in ACTIVE_STATES
            ]
        results = [
            {"job_id": job_id, **self.kill(owner, job_id, reason)}
            for job_id in targets
        ]
        return {
            "owner": owner,
            "requested": len(results),
            "cancelled_before_start": sum(
                1 for r in results if r.get("outcome") == "cancelled-before-start"),
            "cancellation_requested": sum(
                1 for r in results if r.get("outcome") == "cancellation-requested"),
            "already_finished": sum(
                1 for r in results if r.get("outcome") == "already-finished"),
            "results": results,
        }

    def kill(self, owner: str, job_id: str, reason: str = "User requested cancellation.") -> dict[str, Any]:
        """Request cooperative cancellation; running work settles only after it actually stops."""
        owner = self._validate_owner(owner)
        job_id = self._validate_id(job_id)
        reason = " ".join(str(reason or "").split())[:160] or "User requested cancellation."
        settled_notice = None
        with self._condition:
            record = self._owned_locked(owner, job_id)
            if record.status in TERMINAL_STATES:
                return {"outcome": "already-finished", "job": self._view(record)}
            record.cancel_event.set()
            record.kill_requested = True
            record.detail = reason
            record.updated_at = _now()
            future = record.future
            if future is None:
                # Queued, never submitted: remove it from the pending priority
                # heap so no worker ever dequeues it.
                self._pending = [
                    entry for entry in self._pending if entry[2] != job_id]
                heapq.heapify(self._pending)
                self._settle_locked(record, "killed", reason)
                settled_notice = self._settled_notice(record)
                outcome = "cancelled-before-start"
            elif future.cancel():
                self._settle_locked(record, "killed", reason)
                settled_notice = self._settled_notice(record)
                outcome = "cancelled-before-start"
            else:
                record.status = "stopping"
                self._persist(record)
                outcome = "cancellation-requested"
            self._condition.notify_all()
            result = {"outcome": outcome, "job": self._view(record)}
        if settled_notice is not None:
            self._emit_notice(settled_notice)
        return result

    def wait(self, owner: str, job_id: str, timeout_ms: int = 30_000) -> dict[str, Any]:
        owner = self._validate_owner(owner)
        job_id = self._validate_id(job_id)
        timeout_ms = max(0, min(int(timeout_ms), 60_000))
        with self._condition:
            record = self._owned_locked(owner, job_id)
            if record.status not in TERMINAL_STATES and timeout_ms:
                self._condition.wait_for(
                    lambda: record.status in TERMINAL_STATES,
                    timeout=timeout_ms / 1000.0,
                )
            return self._view(record)

    def _prune_locked(self) -> None:
        while len(self._jobs) >= self.max_jobs:
            candidate = next(
                (job_id for job_id in self._order
                 if job_id in self._jobs and self._jobs[job_id].status in TERMINAL_STATES),
                None,
            )
            if candidate is None:
                return
            self._jobs.pop(candidate, None)
            try:
                self._order.remove(candidate)
            except ValueError:
                pass

    def integrity_report(self) -> dict[str, Any]:
        with self._lock:
            return {
                "jobs": len(self._jobs),
                "active": sum(1 for item in self._jobs.values() if item.status in ACTIVE_STATES),
                "queued": sum(1 for item in self._jobs.values() if item.status == "queued"),
                "priority_queue_depth": self._executor._work_queue.qsize()
                if hasattr(self._executor, "_work_queue") else 0,
                "closed": self._closed,
                "persistence": self._store is not None and self._store.available,
                "limits": {
                    "workers": self.max_workers,
                    "per_owner": self.max_concurrent_per_owner,
                    "retained_bytes": self.retain_bytes,
                },
            }

    def close(self, wait: bool = False) -> None:
        settled_notices = []
        interrupted_rows = []
        with self._condition:
            if self._closed:
                return
            self._closed = True
            self._draining = bool(wait)
            active = [item for item in self._jobs.values() if item.status in ACTIVE_STATES]
            for record in active:
                record.cancel_event.set()
                record.detail = "VEIO is shutting down."
                record.updated_at = _now()
                future = record.future
                if future is not None and future.cancel():
                    self._settle_locked(record, "killed", "Cancelled during VEIO shutdown before start.")
                    settled_notices.append(self._settled_notice(record))
                else:
                    record.status = "stopping"
                    # The process is going away: the durable truth for this job is
                    # "interrupted", not "stopping", so the next startup can surface
                    # it (and resume it when the producer declared that safe).
                    interrupted_rows.append(record)
            self._persist_interrupted_locked(interrupted_rows)
            pending_killed = []
            for entry in self._pending:
                record = self._jobs.get(entry[2])
                if record is None or record.settled_event.is_set():
                    continue
                record.cancel_event.set()
                self._settle_locked(record, "killed",
                                    "Cancelled during VEIO shutdown before start.")
                pending_killed.append(self._settled_notice(record))
            self._pending.clear()
            self._condition.notify_all()
        for notice in settled_notices + pending_killed:
            self._emit_notice(notice)
        self._executor.shutdown(wait=bool(wait), cancel_futures=True)

    def _persist_interrupted_locked(self, records: list[_JobRecord]) -> None:
        journal = getattr(self, "_journal", None)
        if journal is not None:
            for record in records:
                try:
                    journal.append({"ts": _now(), "event": "interrupted",
                                    "job_id": record.job_id, "kind": record.kind,
                                    "owner": record.owner, "status": INTERRUPTED_STATE,
                                    "label": record.label, "detail": record.detail})
                except Exception:
                    pass
        store = self._store
        if store is None:
            return
        for record in records:
            try:
                store.upsert({
                    "job_id": record.job_id, "kind": record.kind, "label": record.label,
                    "owner": record.owner, "status": INTERRUPTED_STATE,
                    "progress": record.progress, "detail": record.detail,
                    "error_type": record.error_type, "result": record.result,
                    "resumable": record.resumable, "idempotency_key": record.idempotency_key,
                    "wake_on_complete": record.wake_on_complete, "checkpoint": record.checkpoint,
                    "params": record.params, "resume_count": record.resume_count,
                    "created_at": record.created_at, "started_at": record.started_at,
                    "finished_at": "", "updated_at": _now(),
                })
            except Exception:
                return


__all__ = ["AgentJobRegistry", "AgentJobError", "JobHandle", "JobResult", "JobStore",
           "JobEventJournal",
           "ACTIVE_STATES", "TERMINAL_STATES", "INTERRUPTED_STATE"]
