# -*- coding: utf-8 -*-
"""Append-only, hash-chained audit history for VEIO app connections.

Only an allow-listed set of operational fields is persisted. Account names,
email addresses, tokens, authorization headers, payloads and provider responses
are never written. The ledger is local-only, path-safe and fail-closed if the
existing history is malformed or its chain digest no longer verifies.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import tempfile
import threading
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping

from modules.foundation.path_safety import has_reparse_component, path_lock
from modules.foundation.secrets import scrub_text


LEDGER_FORMAT = "veio.connection-activity"
LEDGER_VERSION = 1
MAX_LEDGER_BYTES = 4 * 1024 * 1024
MAX_LEDGER_EVENTS = 5000
MAX_EVENT_NAME = 120
MAX_PROVIDER_NAME = 48
MAX_ACTION_NAME = 100
MAX_REASON_CHARS = 180
MAX_FILTER_LIMIT = 1000
GENESIS_DIGEST = "0" * 64

_EVENT_NAME = re.compile(r"^[a-z][a-z0-9_.-]{0,119}$")
_PROVIDER = re.compile(r"^[a-z][a-z0-9_.-]{0,47}$")
_ACTION = re.compile(r"^[a-z][a-z0-9_.-]{0,99}$")
_REASON = re.compile(r"^[a-z][a-z0-9_.-]{0,119}$")
_SENSITIVE_FIELDS = frozenset({
    "account", "account_name", "email", "user", "user_id", "username",
    "access_token", "refresh_token", "id_token", "token", "token_ref",
    "client_secret", "authorization", "authorization_code",
    "code_verifier", "password", "payload", "arguments", "response",
    "headers", "body", "prompt", "message",
})
_ALLOWED_FIELDS = frozenset({
    "provider", "action", "status", "decision", "reason_code",
    "units", "scope_digest", "request_id", "source",
})


def project_connection_activity_payload(payload: Mapping[str, object] | None) -> dict:
    """Return only fields permitted by the local activity-ledger privacy contract.

    The adapter uses this projection before append so personal, secret, or
    unfamiliar fields cannot make an otherwise useful audit event disappear.
    The ledger still validates every retained value independently.
    """
    if not isinstance(payload, Mapping):
        return {}
    return {key: payload[key] for key in _ALLOWED_FIELDS if key in payload}


class ConnectionActivityError(RuntimeError):
    """Malformed, tampered or unsafe connection activity log."""


@dataclass(frozen=True, slots=True)
class ConnectionActivityEvent:
    sequence: int
    event_id: str
    timestamp: str
    event_name: str
    provider: str
    action: str
    status: str
    decision: str
    reason_code: str
    units: int | None
    scope_digest: str
    request_id: str
    source: str
    previous_digest: str
    digest: str

    def to_dict(self) -> dict:
        return {
            "sequence": self.sequence,
            "event_id": self.event_id,
            "timestamp": self.timestamp,
            "event_name": self.event_name,
            "provider": self.provider,
            "action": self.action,
            "status": self.status,
            "decision": self.decision,
            "reason_code": self.reason_code,
            "units": self.units,
            "scope_digest": self.scope_digest,
            "request_id": self.request_id,
            "source": self.source,
            "previous_digest": self.previous_digest,
            "digest": self.digest,
        }


@dataclass(frozen=True, slots=True)
class ConnectionActivityVerification:
    valid: bool
    event_count: int
    head_digest: str
    last_timestamp: str
    error_code: str

    def to_dict(self) -> dict:
        return {
            "valid": self.valid,
            "event_count": self.event_count,
            "head_digest": self.head_digest,
            "last_timestamp": self.last_timestamp,
            "error_code": self.error_code,
        }


@dataclass(frozen=True, slots=True)
class ConnectionActivityPage:
    events: tuple[ConnectionActivityEvent, ...]
    total_matching: int
    next_sequence: int | None
    head_digest: str

    def to_dict(self) -> dict:
        return {
            "events": [item.to_dict() for item in self.events],
            "total_matching": self.total_matching,
            "next_sequence": self.next_sequence,
            "head_digest": self.head_digest,
        }


def _canonical_json(value: object) -> str:
    try:
        return json.dumps(
            value,
            ensure_ascii=True,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError, OverflowError, RecursionError):
        raise ConnectionActivityError("activity document is not valid JSON") from None


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _safe_text(value: object, maximum: int) -> str:
    if value is None:
        return ""
    if type(value) is not str:
        raise ConnectionActivityError("activity field must be a string")
    value = value.strip()
    if len(value) > maximum or any(ord(char) < 32 for char in value):
        raise ConnectionActivityError("activity field is invalid or exceeds its limit")
    if value:
        scrubbed = scrub_text(value, max_chars=maximum)
        if not scrubbed or scrubbed != value:
            raise ConnectionActivityError("activity field contains credential-like data")
    return value


class ConnectionActivityLedger:
    """Hash-chained local history with bounded retention and cross-process locking.

    The ledger never accepts arbitrary metadata. Only explicitly allow-listed
    operational fields are copied from a caller's audit payload. Unknown fields
    are dropped, while sensitive keys are rejected so callers cannot mistake
    this as a general-purpose event dump.
    """

    def __init__(
        self,
        path: str | Path,
        *,
        clock=None,
        max_events: int = MAX_LEDGER_EVENTS,
        max_bytes: int = MAX_LEDGER_BYTES,
    ):
        if path is None:
            raise ConnectionActivityError("activity ledger path is required")
        if type(max_events) is not int or not 10 <= max_events <= MAX_LEDGER_EVENTS:
            raise ConnectionActivityError("max_events is outside its supported range")
        if type(max_bytes) is not int or not 4096 <= max_bytes <= MAX_LEDGER_BYTES:
            raise ConnectionActivityError("max_bytes is outside its supported range")
        self.path = Path(path).expanduser()
        if self.path.name in ("", ".", ".."):
            raise ConnectionActivityError("activity ledger filename is invalid")
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        if not callable(self._clock):
            raise ConnectionActivityError("clock must be callable")
        self.max_events = max_events
        self.max_bytes = max_bytes
        self._lock = threading.RLock()
        self._file_lock = path_lock(self.path)

    def _now(self) -> str:
        value = self._clock()
        if not isinstance(value, datetime):
            raise ConnectionActivityError("activity clock must return datetime")
        if value.tzinfo is None:
            raise ConnectionActivityError("activity clock must return timezone-aware datetime")
        return value.astimezone(timezone.utc).isoformat(timespec="seconds")

    def _assert_safe_path(self) -> None:
        if has_reparse_component(self.path):
            raise ConnectionActivityError("activity ledger path contains a reparse point")

    @staticmethod
    def _event_payload(event: ConnectionActivityEvent) -> dict:
        return {
            "sequence": event.sequence,
            "event_id": event.event_id,
            "timestamp": event.timestamp,
            "event_name": event.event_name,
            "provider": event.provider,
            "action": event.action,
            "status": event.status,
            "decision": event.decision,
            "reason_code": event.reason_code,
            "units": event.units,
            "scope_digest": event.scope_digest,
            "request_id": event.request_id,
            "source": event.source,
            "previous_digest": event.previous_digest,
        }

    @classmethod
    def _create_event(
        cls,
        *,
        sequence: int,
        event_id: str,
        timestamp: str,
        event_name: str,
        provider: str,
        action: str,
        status: str,
        decision: str,
        reason_code: str,
        units: int | None,
        scope_digest: str,
        request_id: str,
        source: str,
        previous_digest: str,
    ) -> ConnectionActivityEvent:
        values = {
            "sequence": sequence,
            "event_id": event_id,
            "timestamp": timestamp,
            "event_name": event_name,
            "provider": provider,
            "action": action,
            "status": status,
            "decision": decision,
            "reason_code": reason_code,
            "units": units,
            "scope_digest": scope_digest,
            "request_id": request_id,
            "source": source,
            "previous_digest": previous_digest,
        }
        event_digest = _digest(values)
        return ConnectionActivityEvent(**values, digest=event_digest)

    @staticmethod
    def _parse_event(value: object, expected_sequence: int, previous_digest: str) -> ConnectionActivityEvent:
        if type(value) is not dict:
            raise ConnectionActivityError("activity event must be an object")
        expected = {
            "sequence", "event_id", "timestamp", "event_name", "provider",
            "action", "status", "decision", "reason_code", "units",
            "scope_digest", "request_id", "source", "previous_digest", "digest",
        }
        if set(value) != expected:
            raise ConnectionActivityError("activity event shape is invalid")
        if type(value.get("sequence")) is not int or value["sequence"] != expected_sequence:
            raise ConnectionActivityError("activity sequence is not contiguous")
        if type(value.get("event_id")) is not str or not re.fullmatch(r"[a-f0-9]{32}", value["event_id"]):
            raise ConnectionActivityError("activity event id is invalid")
        timestamp = _safe_text(value.get("timestamp"), 80)
        try:
            parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        except ValueError:
            raise ConnectionActivityError("activity timestamp is invalid") from None
        if parsed.tzinfo is None:
            raise ConnectionActivityError("activity timestamp lacks timezone")
        event_name = _safe_text(value.get("event_name"), MAX_EVENT_NAME)
        if not _EVENT_NAME.fullmatch(event_name):
            raise ConnectionActivityError("activity event name is invalid")
        provider = _safe_text(value.get("provider"), MAX_PROVIDER_NAME)
        if provider and not _PROVIDER.fullmatch(provider):
            raise ConnectionActivityError("activity provider is invalid")
        action = _safe_text(value.get("action"), MAX_ACTION_NAME)
        if action and not _ACTION.fullmatch(action):
            raise ConnectionActivityError("activity action is invalid")
        status = _safe_text(value.get("status"), 40)
        decision = _safe_text(value.get("decision"), 40)
        reason_code = _safe_text(value.get("reason_code"), 120)
        if reason_code and not _REASON.fullmatch(reason_code):
            raise ConnectionActivityError("activity reason code is invalid")
        units = value.get("units")
        if units is not None and (type(units) is not int or not 0 <= units <= 1_000_000):
            raise ConnectionActivityError("activity units are invalid")
        scope_digest = _safe_text(value.get("scope_digest"), 64)
        if scope_digest and not re.fullmatch(r"[a-f0-9]{64}", scope_digest):
            raise ConnectionActivityError("activity scope digest is invalid")
        request_id = _safe_text(value.get("request_id"), 80)
        if request_id and not re.fullmatch(r"[a-zA-Z0-9_.:-]{1,80}", request_id):
            raise ConnectionActivityError("activity request id is invalid")
        source = _safe_text(value.get("source"), 80)
        if not source:
            source = ""
        if value.get("previous_digest") != previous_digest:
            raise ConnectionActivityError("activity chain predecessor does not match")
        event = ConnectionActivityEvent(
            sequence=expected_sequence,
            event_id=value["event_id"],
            timestamp=timestamp,
            event_name=event_name,
            provider=provider,
            action=action,
            status=status,
            decision=decision,
            reason_code=reason_code,
            units=units,
            scope_digest=scope_digest,
            request_id=request_id,
            source=source,
            previous_digest=previous_digest,
            digest=value["digest"],
        )
        if event.digest != _digest(ConnectionActivityLedger._event_payload(event)):
            raise ConnectionActivityError("activity event digest does not match")
        return event

    def _read_unlocked(self) -> tuple[ConnectionActivityEvent, ...]:
        self._assert_safe_path()
        if not self.path.exists():
            return ()
        try:
            if self.path.stat().st_size > self.max_bytes:
                raise ConnectionActivityError("activity ledger exceeds its size limit")
            raw = self.path.read_bytes()
        except ConnectionActivityError:
            raise
        except OSError:
            raise ConnectionActivityError("activity ledger could not be read safely") from None
        self._assert_safe_path()
        try:
            document = json.loads(raw.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError):
            raise ConnectionActivityError("activity ledger is not valid UTF-8 JSON") from None
        if type(document) is not dict or set(document) != {"format", "version", "events", "head_digest"}:
            raise ConnectionActivityError("activity ledger document shape is invalid")
        if document.get("format") != LEDGER_FORMAT or document.get("version") != LEDGER_VERSION:
            raise ConnectionActivityError("activity ledger format is unsupported")
        rows = document.get("events")
        if type(rows) is not list or len(rows) > self.max_events:
            raise ConnectionActivityError("activity event list exceeds its limit")
        events: list[ConnectionActivityEvent] = []
        previous = GENESIS_DIGEST
        for index, row in enumerate(rows, start=1):
            event = self._parse_event(row, index, previous)
            events.append(event)
            previous = event.digest
        if document.get("head_digest") != previous:
            raise ConnectionActivityError("activity chain head digest does not match")
        return tuple(events)

    def _write_unlocked(self, events: tuple[ConnectionActivityEvent, ...]) -> None:
        document = {
            "format": LEDGER_FORMAT,
            "version": LEDGER_VERSION,
            "events": [item.to_dict() for item in events],
            "head_digest": events[-1].digest if events else GENESIS_DIGEST,
        }
        encoded = _canonical_json(document).encode("utf-8")
        if len(encoded) > self.max_bytes:
            raise ConnectionActivityError("activity ledger exceeds its size limit")
        self._assert_safe_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._assert_safe_path()
        descriptor, temporary = tempfile.mkstemp(
            prefix=".veio-connection-activity-",
            suffix=".tmp",
            dir=str(self.path.parent),
        )
        try:
            with os.fdopen(descriptor, "wb") as handle:
                try:
                    os.fchmod(handle.fileno(), 0o600)
                except (AttributeError, OSError):
                    pass
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            self._assert_safe_path()
            os.replace(temporary, self.path)
            try:
                directory_fd = os.open(self.path.parent, os.O_RDONLY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
            except OSError:
                pass
        except Exception:
            try:
                os.unlink(temporary)
            except OSError:
                pass
            raise

    @staticmethod
    def _normalize_payload(payload: Mapping[str, object] | None) -> dict:
        if payload is None:
            return {}
        if not isinstance(payload, Mapping):
            raise ConnectionActivityError("activity payload must be a mapping")
        for key in payload:
            normalized = str(key).strip().lower()
            if normalized in _SENSITIVE_FIELDS:
                raise ConnectionActivityError("activity payload contains a personal or secret field")
        unknown = {
            str(key).strip().lower() for key in payload
        } - _ALLOWED_FIELDS
        if unknown:
            # Do not persist unfamiliar metadata by default. Unknown fields are
            # ignored rather than serialized by an extensible dictionary dump.
            pass
        selected: dict = {}
        for key in _ALLOWED_FIELDS:
            if key not in payload:
                continue
            value = payload[key]
            if key == "units":
                if type(value) is not int or not 0 <= value <= 1_000_000:
                    raise ConnectionActivityError("activity units must be a bounded integer")
                selected[key] = value
                continue
            maximum = 64 if key == "scope_digest" else 80 if key in ("request_id", "source") else 120 if key == "reason_code" else MAX_ACTION_NAME if key == "action" else MAX_PROVIDER_NAME if key == "provider" else 40
            selected[key] = _safe_text(value, maximum)
        if selected.get("provider") and not _PROVIDER.fullmatch(selected["provider"]):
            raise ConnectionActivityError("activity provider is invalid")
        if selected.get("action") and not _ACTION.fullmatch(selected["action"]):
            raise ConnectionActivityError("activity action is invalid")
        if selected.get("reason_code") and not _REASON.fullmatch(selected["reason_code"]):
            raise ConnectionActivityError("activity reason code is invalid")
        if selected.get("scope_digest") and not re.fullmatch(r"[a-f0-9]{64}", selected["scope_digest"]):
            raise ConnectionActivityError("activity scope digest is invalid")
        return selected

    def append(
        self,
        event_name: str,
        payload: Mapping[str, object] | None = None,
    ) -> ConnectionActivityEvent:
        """Append one allow-listed, secret-free event and verify the prior chain."""
        name = _safe_text(event_name, MAX_EVENT_NAME)
        if not _EVENT_NAME.fullmatch(name):
            raise ConnectionActivityError("activity event name is invalid")
        safe = self._normalize_payload(payload)
        with self._lock:
            with self._file_lock:
                rows = self._read_unlocked()
                if len(rows) >= self.max_events:
                    raise ConnectionActivityError("activity event capacity reached")
                event = self._create_event(
                    sequence=len(rows) + 1,
                    event_id=uuid.uuid4().hex,
                    timestamp=self._now(),
                    event_name=name,
                    provider=safe.get("provider", ""),
                    action=safe.get("action", ""),
                    status=safe.get("status", ""),
                    decision=safe.get("decision", ""),
                    reason_code=safe.get("reason_code", ""),
                    units=safe.get("units"),
                    scope_digest=safe.get("scope_digest", ""),
                    request_id=safe.get("request_id", ""),
                    source=safe.get("source", ""),
                    previous_digest=rows[-1].digest if rows else GENESIS_DIGEST,
                )
                candidate = rows + (event,)
                self._write_unlocked(candidate)
                return event

    def verify(self) -> ConnectionActivityVerification:
        """Verify the entire chain and return a compact non-secret summary."""
        try:
            with self._lock:
                with self._file_lock:
                    events = self._read_unlocked()
            return ConnectionActivityVerification(
                valid=True,
                event_count=len(events),
                head_digest=events[-1].digest if events else GENESIS_DIGEST,
                last_timestamp=events[-1].timestamp if events else "",
                error_code="",
            )
        except ConnectionActivityError as exc:
            return ConnectionActivityVerification(
                valid=False,
                event_count=0,
                head_digest="",
                last_timestamp="",
                error_code=type(exc).__name__,
            )

    def query(
        self,
        *,
        provider: str = "",
        event_name: str = "",
        action: str = "",
        after_sequence: int = 0,
        limit: int = 100,
    ) -> ConnectionActivityPage:
        """Read a bounded page, oldest first, with a lossless forward cursor."""
        if type(after_sequence) is not int or after_sequence < 0:
            raise ConnectionActivityError("after_sequence must be a non-negative integer")
        if type(limit) is not int or not 1 <= limit <= MAX_FILTER_LIMIT:
            raise ConnectionActivityError("query limit must be within its supported range")
        if provider and not _PROVIDER.fullmatch(provider.strip().lower()):
            raise ConnectionActivityError("provider filter is invalid")
        if event_name and not _EVENT_NAME.fullmatch(event_name):
            raise ConnectionActivityError("event filter is invalid")
        if action and not _ACTION.fullmatch(action.strip().lower()):
            raise ConnectionActivityError("action filter is invalid")
        with self._lock:
            with self._file_lock:
                events = self._read_unlocked()
        selected = [
            item for item in events
            if item.sequence > after_sequence
            and (not provider or item.provider == provider.strip().lower())
            and (not event_name or item.event_name == event_name)
            and (not action or item.action == action.strip().lower())
        ]
        total = len(selected)
        # Forward cursor semantics: return the earliest unseen rows first so
        # after_sequence=next_sequence never skips or repeats a row.
        page = tuple(selected[:limit])
        next_sequence = page[-1].sequence if page else None
        return ConnectionActivityPage(
            events=page,
            total_matching=total,
            next_sequence=next_sequence,
            head_digest=events[-1].digest if events else GENESIS_DIGEST,
        )

    def export_document(self) -> dict:
        """Return the verified ledger document with a separate export digest."""
        with self._lock:
            with self._file_lock:
                events = self._read_unlocked()
        payload = {
            "format": LEDGER_FORMAT,
            "version": LEDGER_VERSION,
            "events": [item.to_dict() for item in events],
            "head_digest": events[-1].digest if events else GENESIS_DIGEST,
        }
        return {**payload, "export_digest": _digest(payload)}


__all__ = [
    "ConnectionActivityError",
    "ConnectionActivityEvent",
    "ConnectionActivityLedger",
    "ConnectionActivityPage",
    "ConnectionActivityVerification",
    "project_connection_activity_payload",
    "GENESIS_DIGEST",
    "LEDGER_FORMAT",
    "LEDGER_VERSION",
]
