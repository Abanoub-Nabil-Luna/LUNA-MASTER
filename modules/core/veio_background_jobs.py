"""Owner-fenced in-process background jobs for VEIO agents.

The registry owns identity, lifecycle, output retention and cancellation requests.
Producers own the actual work and must cooperate with the cancellation Event.
No producer receives implicit permissions: sensitive work must pass VEIO's
existing central approval gate before the job is registered.
"""
from __future__ import annotations

from collections import deque
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import Condition, Event, RLock
from typing import Any, Callable
import re
import uuid


ACTIVE_STATES = {"queued", "running", "stopping"}
TERMINAL_STATES = {"completed", "killed", "failed"}
_JOB_KIND = re.compile(r"^[a-z][a-z0-9_-]{0,23}$")
_JOB_ID = re.compile(r"^[a-z][a-z0-9_-]{0,23}-[0-9a-f]{16}$")
_STREAMS = {"stdout", "stderr", "log"}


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


class JobHandle:
    """Narrow producer handle for appending output, progress and checking cancellation."""

    def __init__(self, registry: "AgentJobRegistry", job_id: str):
        self._registry = registry
        self.id = job_id

    def append(self, text: Any, stream: str = "stdout") -> None:
        self._registry._append(self.id, str(text), stream)

    def update_progress(self, value: Any) -> None:
        self._registry._progress(self.id, str(value))

    @property
    def cancelled(self) -> bool:
        return self._registry._cancelled(self.id)

    def raise_if_cancelled(self) -> None:
        if self.cancelled:
            raise AgentJobError("The job was cancelled.", "JOB_CANCELLED")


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
        self._listeners: list[Callable[[dict[str, Any]], None]] = []
        self._closed = False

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
        return {
            "event": "job.settled",
            "job_id": record.job_id,
            "owner": record.owner,
            "kind": record.kind,
            "status": record.status,
        }

    def _emit_notice(self, payload: dict[str, Any]) -> None:
        with self._lock:
            listeners = list(self._listeners)
        for listener in listeners:
            try:
                listener(dict(payload))
            except Exception:
                # UI observers must never change a producer's completion outcome.
                continue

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
            record = _JobRecord(job_id=job_id, kind=kind, label=label, owner=owner)
            self._jobs[job_id] = record
            self._order.append(job_id)
            try:
                record.future = self._executor.submit(self._run, job_id, runner)
            except Exception:
                self._jobs.pop(job_id, None)
                try:
                    self._order.remove(job_id)
                except ValueError:
                    pass
                raise AgentJobError("The background worker could not be started.",
                                    "JOB_START_FAILED") from None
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

    def _settle_locked(self, record: _JobRecord, status: str, detail: str) -> None:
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
        self._condition.notify_all()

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
            return rows[:limit]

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
            if future is not None and future.cancel():
                self._settle_locked(record, "killed", reason)
                settled_notice = self._settled_notice(record)
                outcome = "cancelled-before-start"
            else:
                record.status = "stopping"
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
                "closed": self._closed,
                "limits": {
                    "workers": self.max_workers,
                    "per_owner": self.max_concurrent_per_owner,
                    "retained_bytes": self.retain_bytes,
                },
            }

    def close(self, wait: bool = False) -> None:
        settled_notices = []
        with self._condition:
            if self._closed:
                return
            self._closed = True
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
            self._condition.notify_all()
        for notice in settled_notices:
            self._emit_notice(notice)
        self._executor.shutdown(wait=bool(wait), cancel_futures=True)


__all__ = ["AgentJobRegistry", "AgentJobError", "JobHandle", "JobResult", "ACTIVE_STATES", "TERMINAL_STATES"]
