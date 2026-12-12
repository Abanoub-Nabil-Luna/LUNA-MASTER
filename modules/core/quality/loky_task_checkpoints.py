# -*- coding: utf-8 -*-
"""نقاط فحص (Checkpoint/Resume) لمهام الوكيل — نمط مستوحى من LangGraph (MIT).

القواعد:
- اختيار صريح: LOKY_TASK_CHECKPOINTS=1. بدون المتغير لا يُكتب أي شيء.
- مخزن محلي SQLite واحد على الجهاز (LOKY_CHECKPOINT_DB أو ~/.veio/checkpoints.sqlite).
- بلا شبكة ولا بوابة: حفظ حالة داخلية فقط.
- المهام المتوقفة (وقت/خطوات/إيقاف يدوي) تبقى "مفتوحة" ويمكن استئنافها؛ النجاح يقفلها.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import threading
import time


class CheckpointError(RuntimeError):
    """خطأ في مخزن نقاط الفحص."""


def enabled() -> bool:
    return os.getenv('LOKY_TASK_CHECKPOINTS', '').strip().lower() in {'1', 'true', 'yes'}


def default_db_path() -> str:
    custom = os.getenv('LOKY_CHECKPOINT_DB', '').strip()
    if custom:
        return custom
    return os.path.join(os.path.expanduser('~'), '.veio', 'checkpoints.sqlite')


def task_key_for(task: str) -> str:
    """مفتاح مستقر للمهمة: hash للنص المنظف — لا بيانات حساسة في المفتاح."""
    normalized = ' '.join(str(task or '').split()).casefold()
    return hashlib.sha1(normalized.encode('utf-8')).hexdigest()[:16]


class CheckpointStore:
    """مخزن نقاط فحص محلي بسيط فوق SQLite."""

    def __init__(self, db_path: str = ''):
        self._db_path = str(db_path or default_db_path())
        self._lock = threading.RLock()
        self._conn: sqlite3.Connection | None = None

    def _db(self) -> sqlite3.Connection:
        if self._conn is not None:
            return self._conn
        parent = os.path.dirname(self._db_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        conn = sqlite3.connect(self._db_path)
        conn.execute(
            'CREATE TABLE IF NOT EXISTS task_checkpoints ('
            ' task_key TEXT PRIMARY KEY,'
            ' task TEXT NOT NULL,'
            ' step INTEGER NOT NULL DEFAULT 0,'
            ' snapshot TEXT NOT NULL DEFAULT "[]",'
            ' done INTEGER NOT NULL DEFAULT 0,'
            ' updated_at REAL NOT NULL)'
        )
        conn.commit()
        self._conn = conn
        return conn

    def save(self, task: str, step: int, snapshot: list[dict]) -> None:
        key = task_key_for(task)
        with self._lock:
            conn = self._db()
            conn.execute(
                'INSERT INTO task_checkpoints (task_key, task, step, snapshot, done, updated_at) '
                'VALUES (?, ?, ?, ?, 0, ?) '
                'ON CONFLICT(task_key) DO UPDATE SET task=excluded.task, step=excluded.step, '
                'snapshot=excluded.snapshot, done=0, updated_at=excluded.updated_at',
                (key, str(task or ''), max(0, int(step)),
                 json.dumps(snapshot or [], ensure_ascii=False)[:20000], time.time()),
            )
            conn.commit()

    def latest(self, task: str) -> dict | None:
        key = task_key_for(task)
        with self._lock:
            conn = self._db()
            row = conn.execute(
                'SELECT task, step, snapshot, done, updated_at FROM task_checkpoints WHERE task_key = ?',
                (key,),
            ).fetchone()
        if not row:
            return None
        try:
            snapshot = json.loads(row[2]) if isinstance(row[2], str) else []
        except ValueError:
            snapshot = []
        return {'task': row[0], 'step': int(row[1]), 'snapshot': snapshot,
                'done': bool(row[3]), 'updated_at': float(row[4])}

    def mark_done(self, task: str) -> None:
        key = task_key_for(task)
        with self._lock:
            conn = self._db()
            conn.execute('UPDATE task_checkpoints SET done = 1, updated_at = ? WHERE task_key = ?',
                         (time.time(), key))
            conn.commit()

    def list_open(self, limit: int = 20) -> list[dict]:
        with self._lock:
            conn = self._db()
            rows = conn.execute(
                'SELECT task, step, done, updated_at FROM task_checkpoints '
                'WHERE done = 0 ORDER BY updated_at DESC LIMIT ?',
                (max(1, int(limit)),),
            ).fetchall()
        return [{'task': r[0], 'step': int(r[1]), 'done': False, 'updated_at': float(r[2 + 1])}
                for r in rows]

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                try:
                    self._conn.close()
                finally:
                    self._conn = None
