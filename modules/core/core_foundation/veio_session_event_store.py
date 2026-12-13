"""Append-only event journal for VEIO chat sessions.

The legacy JSON file remains the compatibility snapshot and is written first.
This journal mirrors changes after that snapshot is safely saved, so a journal
failure cannot make VEIO prefer a stale database over the user's JSON history.

Beyond the JSON-mirroring session events, the journal records richer live
events that the JSON snapshot cannot express: turn boundaries (started,
completed, failed, cancelled), tool calls (started, completed, failed) and
fork provenance. These journal-only events are stored in side projections and
never alter the session snapshot, so ``sync()`` diffing and ``snapshot()``
stay byte-compatible with the legacy JSON until full state ownership moves
here (closeout plan, phase 2).
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any
import hashlib
import json
import sqlite3


MAX_EVENT_BYTES = 4 * 1024 * 1024

# Live events recorded from the running app; they enrich the journal without
# changing the JSON-compatible session projection. Values are metadata only
# (identifiers, tool names, short error types) — never raw tool arguments or
# message content, matching the "never persist raw tool arguments" contract.
JOURNAL_EVENT_TYPES = frozenset({
    'turn_started', 'turn_completed', 'turn_failed', 'turn_cancelled',
    'tool_call_started', 'tool_call_completed', 'tool_call_failed',
    'session_forked',
})
_JOURNAL_TEXT_LIMITS = {
    'turn_started': (('turn_id', 128),),
    'turn_completed': (('turn_id', 128),),
    'turn_failed': (('turn_id', 128), ('error', 300)),
    'turn_cancelled': (('turn_id', 128),),
    'tool_call_started': (('tool', 128),),
    'tool_call_completed': (('tool', 128),),
    'tool_call_failed': (('tool', 128), ('error_type', 64)),
}
_JOURNAL_SIDE_LIMIT = 1000


class SessionEventStoreError(RuntimeError):
    """The session journal is unavailable, invalid, or has failed integrity checks."""


class SessionEventStore:
    """Hash-chained, append-only journal with a replayable session projection."""

    def __init__(self, path: str | Path):
        self.path = Path(path).expanduser()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        self._db: sqlite3.Connection | None = None
        self._sessions: dict[str, dict[str, Any]] = {}
        self._order: list[str] = []
        self._active_id: str | None = None
        self._journal: dict[str, list[dict[str, Any]]] = {}
        self._integrity_ok = True
        self._event_count = 0
        self._last_hash = "0" * 64

        try:
            db = sqlite3.connect(str(self.path), timeout=10, check_same_thread=False)
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA busy_timeout=10000")
            db.execute("""
                CREATE TABLE IF NOT EXISTS chat_session_events (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    session_id TEXT,
                    occurred_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_chat_session_events_session
                ON chat_session_events(session_id, seq)
            """)
            db.executescript("""
                CREATE TRIGGER IF NOT EXISTS chat_session_events_no_update
                BEFORE UPDATE ON chat_session_events
                BEGIN SELECT RAISE(ABORT, 'chat session journal is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS chat_session_events_no_delete
                BEFORE DELETE ON chat_session_events
                BEGIN SELECT RAISE(ABORT, 'chat session journal is append-only'); END;
            """)
            db.commit()
            self._db = db
            self._restore()
        except Exception as exc:
            if self._db is not None:
                try:
                    self._db.close()
                except Exception:
                    pass
                self._db = None
            raise SessionEventStoreError(
                f"Could not initialize the chat session journal ({type(exc).__name__})."
            ) from None

    @staticmethod
    def _canonical(value: Any) -> str:
        try:
            raw = json.dumps(
                value, ensure_ascii=False, sort_keys=True,
                separators=(",", ":"), allow_nan=False,
            )
        except (TypeError, ValueError, UnicodeError) as exc:
            raise SessionEventStoreError("Session events must contain finite JSON data.") from exc
        if len(raw.encode("utf-8")) > MAX_EVENT_BYTES:
            raise SessionEventStoreError("A session event exceeds the 4 MiB size limit.")
        return raw

    @staticmethod
    def _hash(seq: int, event_type: str, session_id: str | None,
              occurred_at: str, payload_json: str, previous_hash: str) -> str:
        material = "\0".join((
            str(seq), event_type, session_id or "", occurred_at,
            previous_hash, payload_json,
        ))
        return hashlib.sha256(material.encode("utf-8")).hexdigest()

    @staticmethod
    def _clean_session(value: Any) -> dict[str, Any]:
        if not isinstance(value, dict):
            raise SessionEventStoreError("A chat session must be a JSON object.")
        session = json.loads(SessionEventStore._canonical(value))
        session_id = str(session.get("id", "")).strip()
        if not session_id or len(session_id) > 128:
            raise SessionEventStoreError("A chat session has an invalid ID.")
        messages = session.get("messages", [])
        if not isinstance(messages, list) or any(not isinstance(item, dict) for item in messages):
            raise SessionEventStoreError("A chat session messages field must be a list of objects.")
        session["id"] = session_id
        return session

    def _apply(self, event_type: str, session_id: str | None, payload: dict[str, Any]) -> None:
        if event_type == "session_imported":
            session = self._clean_session(payload.get("session"))
            sid = session["id"]
            if sid not in self._sessions:
                self._order.append(sid)
            self._sessions[sid] = session
        elif event_type == "session_created":
            sid = str(session_id or "")
            if not sid or sid in self._sessions:
                raise SessionEventStoreError("Duplicate or missing session ID in create event.")
            metadata = payload.get("metadata")
            if not isinstance(metadata, dict):
                raise SessionEventStoreError("Session create metadata is invalid.")
            session = json.loads(self._canonical(metadata))
            session["id"] = sid
            session["messages"] = []
            self._sessions[sid] = session
            self._order.append(sid)
        elif event_type == "message_appended":
            sid = str(session_id or "")
            if sid not in self._sessions:
                raise SessionEventStoreError("Message event refers to an unknown session.")
            message = payload.get("message")
            if not isinstance(message, dict):
                raise SessionEventStoreError("Appended chat message is invalid.")
            self._sessions[sid].setdefault("messages", []).append(
                json.loads(self._canonical(message))
            )
        elif event_type == "messages_replaced":
            sid = str(session_id or "")
            if sid not in self._sessions or not isinstance(payload.get("messages"), list):
                raise SessionEventStoreError("Replacement message list is invalid.")
            self._sessions[sid]["messages"] = json.loads(self._canonical(payload["messages"]))
        elif event_type == "session_metadata_updated":
            sid = str(session_id or "")
            metadata = payload.get("metadata")
            if sid not in self._sessions or not isinstance(metadata, dict):
                raise SessionEventStoreError("Session metadata update is invalid.")
            messages = self._sessions[sid].get("messages", [])
            clean = json.loads(self._canonical(metadata))
            clean["id"] = sid
            clean["messages"] = messages
            self._sessions[sid] = clean
        elif event_type == "session_deleted":
            sid = str(session_id or "")
            self._sessions.pop(sid, None)
            self._order = [item for item in self._order if item != sid]
            if self._active_id == sid:
                self._active_id = None
        elif event_type == "session_order_changed":
            order = payload.get("order")
            if not isinstance(order, list) or set(order) != set(self._sessions) or len(order) != len(self._sessions):
                raise SessionEventStoreError("Session order event is invalid.")
            self._order = [str(item) for item in order]
        elif event_type == "active_session_changed":
            active = payload.get("active_id")
            if active is not None and str(active) not in self._sessions:
                raise SessionEventStoreError("Active session event refers to an unknown session.")
            self._active_id = None if active is None else str(active)
        elif event_type in JOURNAL_EVENT_TYPES:
            sid = str(session_id or "")
            if not sid or sid not in self._sessions:
                raise SessionEventStoreError("Journal event refers to an unknown session.")
            bucket = self._journal.setdefault(sid, [])
            bucket.append(self._journal_record(event_type, sid, payload))
            if len(bucket) > _JOURNAL_SIDE_LIMIT:
                del bucket[: len(bucket) - _JOURNAL_SIDE_LIMIT]
        else:
            raise SessionEventStoreError(f"Unknown chat event type: {event_type}")

    @staticmethod
    def _journal_record(event_type: str, session_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        record: dict[str, Any] = {"kind": event_type, "session_id": session_id}
        if event_type == "session_forked":
            fork_id = str(payload.get("fork_id", "")).strip()
            if not fork_id or len(fork_id) > 128:
                raise SessionEventStoreError("A fork event has an invalid fork ID.")
            up_to = payload.get("up_to_message_index")
            if not isinstance(up_to, int) or isinstance(up_to, bool) or up_to < 0:
                raise SessionEventStoreError("A fork event has an invalid message index.")
            record["fork_id"] = fork_id
            record["up_to_message_index"] = up_to
            title = str(payload.get("title", "")).strip()
            if title:
                record["title"] = title[:200]
            return record
        for key, limit in _JOURNAL_TEXT_LIMITS[event_type]:
            value = str(payload.get(key, "")).strip()
            if not value or len(value) > limit:
                raise SessionEventStoreError(f"Journal event field {key} is missing or too long.")
            record[key] = value
        return record

    def _restore(self) -> None:
        assert self._db is not None
        rows = self._db.execute(
            "SELECT seq,event_type,session_id,occurred_at,payload_json,previous_hash,event_hash "
            "FROM chat_session_events ORDER BY seq"
        )
        previous = "0" * 64
        expected_seq = 1
        for seq, kind, sid, occurred_at, payload_json, stored_previous, stored_hash in rows:
            digest = self._hash(
                int(seq), str(kind), None if sid is None else str(sid),
                str(occurred_at), str(payload_json), previous,
            )
            if (
                int(seq) != expected_seq
                or str(stored_previous) != previous
                or str(stored_hash) != digest
            ):
                self._integrity_ok = False
                break
            try:
                payload = json.loads(payload_json)
                if not isinstance(payload, dict):
                    raise SessionEventStoreError("Event payload is not an object.")
                self._apply(str(kind), None if sid is None else str(sid), payload)
            except Exception:
                self._integrity_ok = False
                break
            previous = str(stored_hash)
            expected_seq += 1
            self._event_count += 1
        self._last_hash = previous

    def _append(self, event_type: str, session_id: str | None,
                payload: dict[str, Any]) -> None:
        if not self._integrity_ok or self._db is None:
            raise SessionEventStoreError("The chat session journal is not writable.")
        payload_json = self._canonical(payload)
        occurred_at = datetime.now(timezone.utc).isoformat(timespec="microseconds")
        try:
            self._db.execute("BEGIN IMMEDIATE")
            row = self._db.execute(
                "SELECT seq,event_hash FROM chat_session_events ORDER BY seq DESC LIMIT 1"
            ).fetchone()
            seq = int(row[0]) + 1 if row else 1
            previous = str(row[1]) if row else "0" * 64
            digest = self._hash(seq, event_type, session_id, occurred_at, payload_json, previous)
            self._db.execute(
                "INSERT INTO chat_session_events(event_type,session_id,occurred_at,payload_json,previous_hash,event_hash) "
                "VALUES(?,?,?,?,?,?)",
                (event_type, session_id, occurred_at, payload_json, previous, digest),
            )
            self._db.commit()
        except Exception as exc:
            try:
                self._db.rollback()
            except Exception:
                pass
            raise SessionEventStoreError(
                f"Could not append a chat event ({type(exc).__name__})."
            ) from None
        self._apply(event_type, session_id, payload)
        self._event_count += 1
        self._last_hash = digest

    def sync(self, state: dict[str, Any]) -> int:
        """Append only the changes between the current projection and a JSON snapshot."""
        with self._lock:
            if not self._integrity_ok:
                raise SessionEventStoreError("Chat session journal integrity check failed.")
            if not isinstance(state, dict) or not isinstance(state.get("sessions"), list):
                raise SessionEventStoreError("Chat snapshot must contain a sessions list.")
            incoming = [self._clean_session(item) for item in state["sessions"]]
            incoming_ids = [item["id"] for item in incoming]
            if len(set(incoming_ids)) != len(incoming_ids):
                raise SessionEventStoreError("Chat snapshot contains duplicate session IDs.")
            target = {item["id"]: item for item in incoming}
            added = 0

            for session in incoming:
                sid = session["id"]
                current = self._sessions.get(sid)
                metadata = {k: v for k, v in session.items() if k != "messages"}
                messages = session.get("messages", [])
                if current is None:
                    self._append("session_created", sid, {"metadata": metadata})
                    added += 1
                    for message in messages:
                        self._append("message_appended", sid, {"message": message})
                        added += 1
                    continue

                old_metadata = {k: v for k, v in current.items() if k != "messages"}
                if self._canonical(old_metadata) != self._canonical(metadata):
                    self._append("session_metadata_updated", sid, {"metadata": metadata})
                    added += 1

                old_messages = current.get("messages", [])
                if old_messages != messages:
                    if len(messages) >= len(old_messages) and messages[:len(old_messages)] == old_messages:
                        for message in messages[len(old_messages):]:
                            self._append("message_appended", sid, {"message": message})
                            added += 1
                    else:
                        self._append("messages_replaced", sid, {"messages": messages})
                        added += 1

            for sid in list(self._order):
                if sid not in target:
                    self._append("session_deleted", sid, {})
                    added += 1

            if self._order != incoming_ids:
                self._append("session_order_changed", None, {"order": incoming_ids})
                added += 1

            active_id = state.get("active_id")
            active_id = None if active_id is None else str(active_id)
            if active_id is not None and active_id not in target:
                raise SessionEventStoreError("Chat snapshot active_id does not exist.")
            if active_id != self._active_id:
                self._append("active_session_changed", None, {"active_id": active_id})
                added += 1
            return added

    def record(self, event_type: str, session_id: str | None = None,
               payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """Append a live journal event from the running application.

        Accepts journal-only event types (turns, tool calls, forks) and the
        session event types themselves. Fails closed: an unknown type, an
        invalid payload or an unknown session raises instead of writing a
        partial event. Callers that must never break the chat path should
        wrap this call (see chat_runtime.record_chat_event).
        """
        with self._lock:
            if not self._integrity_ok or self._db is None:
                raise SessionEventStoreError("The chat session journal is not writable.")
            if not isinstance(event_type, str) or not event_type.strip():
                raise SessionEventStoreError("An event type is required.")
            if payload is None:
                payload = {}
            if not isinstance(payload, dict):
                raise SessionEventStoreError("Event payload must be an object.")
            self._append(event_type.strip(), None if session_id is None else str(session_id), payload)
            return {"seq": int(self._event_count), "hash": self._last_hash}

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            if not self._integrity_ok:
                raise SessionEventStoreError("Chat session journal integrity check failed.")
            return {
                "sessions": [deepcopy(self._sessions[sid]) for sid in self._order],
                "active_id": self._active_id,
            }

    def events(self, session_id: str | None = None, limit: int = 200) -> list[dict[str, Any]]:
        with self._lock:
            if self._db is None:
                return []
            limit = max(1, min(int(limit), 2000))
            if session_id is None:
                rows = self._db.execute(
                    "SELECT seq,event_type,session_id,occurred_at,payload_json,event_hash "
                    "FROM chat_session_events ORDER BY seq DESC LIMIT ?", (limit,)
                ).fetchall()
            else:
                rows = self._db.execute(
                    "SELECT seq,event_type,session_id,occurred_at,payload_json,event_hash "
                    "FROM chat_session_events WHERE session_id=? ORDER BY seq DESC LIMIT ?",
                    (str(session_id), limit),
                ).fetchall()
            return [
                {"seq": int(seq), "event": str(kind), "session_id": sid,
                 "occurred_at": str(at), "payload": json.loads(payload), "hash": str(digest)}
                for seq, kind, sid, at, payload, digest in reversed(rows)
            ]

    def integrity_report(self) -> dict[str, Any]:
        with self._lock:
            return {
                "ok": bool(self._integrity_ok),
                "events": int(self._event_count),
                "sessions": len(self._sessions),
                "journal_records": sum(len(bucket) for bucket in self._journal.values()),
                "last_hash": self._last_hash,
            }

    def close(self) -> None:
        with self._lock:
            if self._db is not None:
                self._db.close()
                self._db = None


__all__ = ["SessionEventStore", "SessionEventStoreError", "JOURNAL_EVENT_TYPES"]
