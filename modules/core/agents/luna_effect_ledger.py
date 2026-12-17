# -*- coding: utf-8 -*-
"""سجل المآثر الخارجية — Effect Ledger: ذاكرة idempotency للخطوات ذات الأثر الخارجي.

الفجوة التي يسدها (بنود دورة حياة المهام 52–65): DurableRunner يمنع إعادة
الخطوات المكتملة عبر checkpoint لكل خطوة، لكن الانهيار بين «تطبيق الأثر
الخارجي فعليًا» و«كتابة checkpoint الاكتمال» يترك الأثر غير محسوم: هل
طُبّق مرتين؟ هذه فجوة idempotency على مستوى الأثر نفسه لا على مستوى الخطوة.

العقد:
- كل خطوة خارجية تُنفَّذ عبر المنسق تمر إجباريًا: record_attempt قبل التنفيذ
  ثم record_commit بعده — لا مسار تنفيذ بلا سجل.
- `outcome(key)` هو ما يفحصه المنفّذ قبل التنفيذ: committed يعني الأثر
  طُبّق سابقًا فيُعاد استخدام النتيجة المسجلة بدل التنفيذ ثانيةً.
- attempted بلا commit = أثر غير محسوم (crash بين الأثر والـcheckpoint):
  لا يُعاد تنفيذه تلقائيًا أبدًا — المصالحة صريح باتجاهين:
  * resolve_applied: أُثبت أن الأثر طُبّق فيُسجَّل كـcommitted بلا إعادة تنفيذ.
  * resolve_unapplied: أُثبت أن الأثر لم يطبيق فيسمح بإعادة تنفيذ واحدة.
- فساد السجل على القرص = رفض صريح (fail-closed): سجل السلامة ليس مرآة عرض —
  كتم الفساد يفتح باب التنفيذ المزدوج.
- الخصوصية: لا يُخزَّن نص النتيجة كاملًا — بصمة SHA-256 ورأس مكتوم فقط.
- طبقة نقية بلا شبكة ولا Qt — قرص محلي محدود الحجم بعمليات ذرية.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

from modules.foundation.path_safety import has_reparse_component, path_lock
from modules.foundation.secrets import scrub_text

SCHEMA_VERSION = 1
MAX_RECORDS = 2_000
MAX_LEDGER_FILE_BYTES = 1024 * 1024
MAX_KEY_CHARS = 200
MAX_RESULT_HEAD_CHARS = 200
MAX_NOTE_CHARS = 300
MAX_RERUNS = 10

# مفاتيح idempotency تأتي من DurableRunner (نمط محرف آمن) — السجل يتحقق هو أيضًا.
LEDGER_KEY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")
_REF_RE = re.compile(r"[^A-Za-z0-9_.-]")

STATE_ATTEMPTED = "attempted"
STATE_COMMITTED = "committed"
STATE_RESOLVED_UNAPPLIED = "resolved_unapplied"
_RECORD_STATES = (STATE_ATTEMPTED, STATE_COMMITTED, STATE_RESOLVED_UNAPPLIED)


class EffectLedgerError(ValueError):
    """إدخال غير صالح أو حالة سجل لا تسمح بالعملية المطلوبة."""


def _valid_key(key: Any) -> str:
    value = str(key or "").strip()
    if not value or len(value) > MAX_KEY_CHARS or not LEDGER_KEY_RE.fullmatch(value):
        raise EffectLedgerError("invalid effect key")
    return value


def _clean_ref(value: Any, *, limit: int) -> str:
    return _REF_RE.sub("", str(value or ""))[:limit]


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())


class EffectLedger:
    """سجل قرصي ذري لحالة كل مفتاح أثر خارجي — fail-closed على الفساد."""

    def __init__(self, store_path: str | Path):
        self.store_path = Path(store_path).expanduser()
        self._lock = threading.RLock()

    # --- التخزين ---------------------------------------------------------------
    def _load_locked(self) -> dict[str, dict[str, Any]]:
        """يقرأ السجل كاملًا — فساد الهيكل يرفض العملية كلها ولا يُهمل بصمت."""
        path = self.store_path
        if has_reparse_component(path):
            raise EffectLedgerError("effect ledger path contains a redirected component")
        if not path.exists():
            return {}
        if not path.is_file():
            raise EffectLedgerError("effect ledger path is not a regular file")
        if path.stat().st_size > MAX_LEDGER_FILE_BYTES:
            raise EffectLedgerError("effect ledger exceeds its size limit")
        try:
            with path.open("rb") as stream:
                raw = stream.read(MAX_LEDGER_FILE_BYTES + 1)
            if len(raw) > MAX_LEDGER_FILE_BYTES:
                raise EffectLedgerError("effect ledger exceeds its size limit")
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeError, ValueError, TypeError, RecursionError, OSError) as exc:
            raise EffectLedgerError("effect ledger is corrupt — refusing to operate") from exc
        if type(payload) is not dict or payload.get("schema_version") != SCHEMA_VERSION:
            raise EffectLedgerError("effect ledger has an unsupported schema")
        records = payload.get("records")
        if type(records) is not dict:
            raise EffectLedgerError("effect ledger has invalid records section")
        clean: dict[str, dict[str, Any]] = {}
        for key, row in records.items():
            if type(key) is not str or not LEDGER_KEY_RE.fullmatch(key) or type(row) is not dict:
                raise EffectLedgerError("effect ledger contains an invalid record")
            state = row.get("state")
            if state not in _RECORD_STATES:
                raise EffectLedgerError("effect ledger contains an invalid record state")
            clean[key] = dict(row)
        if len(clean) > MAX_RECORDS:
            raise EffectLedgerError("effect ledger exceeds its record limit")
        return clean

    def _save_locked(self, records: dict[str, dict[str, Any]]) -> None:
        path = self.store_path
        if has_reparse_component(path):
            raise EffectLedgerError("effect ledger path contains a redirected component")
        payload = {"schema_version": SCHEMA_VERSION, "records": records}
        try:
            encoded = json.dumps(payload, ensure_ascii=False, allow_nan=False,
                                 separators=(",", ":")).encode("utf-8")
        except (TypeError, ValueError, RecursionError, OverflowError):
            raise EffectLedgerError("effect ledger payload is not serializable") from None
        if len(encoded) > MAX_LEDGER_FILE_BYTES:
            raise EffectLedgerError("effect ledger exceeds its size limit on write")
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with path_lock(path):
                if has_reparse_component(path):
                    raise EffectLedgerError("effect ledger path changed during write")
                fd, temp_name = tempfile.mkstemp(
                    prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
                temporary = Path(temp_name)
                with os.fdopen(fd, "wb") as stream:
                    stream.write(encoded)
                    stream.flush()
                    os.fsync(stream.fileno())
                if has_reparse_component(temporary) or has_reparse_component(path):
                    raise EffectLedgerError("effect ledger destination changed during write")
                os.replace(temporary, path)
                temporary = None
        except EffectLedgerError:
            raise
        except OSError as exc:
            raise EffectLedgerError("effect ledger could not be written") from exc
        finally:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass

    # --- البروتوكول ---------------------------------------------------------------
    def record_attempt(self, key: str, *, task_id: str, step_id: str) -> dict[str, Any]:
        """يسجّل بدء تنفيذ أثر خارجي — يستدعى قبل التنفيذ حصريًا.

        - committed: الأثر طُبّق — التنفيذ ثانيةً مرفوض (استخدم outcome() أولًا).
        - attempted بلا commit: أثر غير محسوم — القرار مصالحة صريح
          (resolve_applied / resolve_unapplied) لا إعادة صامتة.
        - resolved_unapplied: إعادة تنفيذ واحدة مسموحة بعد إثبات عدم التطبيق.
        """
        safe_key = _valid_key(key)
        tid = _clean_ref(task_id, limit=80)
        sid = _clean_ref(step_id, limit=80)
        with self._lock:
            records = self._load_locked()
            row = records.get(safe_key)
            if row is not None:
                state = row["state"]
                if state == STATE_COMMITTED:
                    raise EffectLedgerError(
                        f"effect {safe_key!r} is already committed — execution refused")
                if state == STATE_ATTEMPTED:
                    if row.get("task_id") == tid and row.get("step_id") == sid:
                        # إعادة محاولة نفس المهمة/الخطوة (retry أو مصالحة معلنة)
                        # — الأثر المنطقي نفسه لا نسخة مكررة منه.
                        records[safe_key] = {**row, "attempt_at": _now_iso()}
                        self._save_locked(records)
                        return dict(records[safe_key])
                    raise EffectLedgerError(
                        f"effect {safe_key!r} has an unresolved attempt — reconciliation required")
                if state == STATE_RESOLVED_UNAPPLIED:
                    reruns = int(row.get("reruns", 0)) + 1
                    if reruns > MAX_RERUNS:
                        raise EffectLedgerError(
                            f"effect {safe_key!r} exceeded its reconciliation rerun limit")
                    records[safe_key] = {
                        **row, "state": STATE_ATTEMPTED, "reruns": reruns,
                        "attempt_at": _now_iso(), "task_id": tid, "step_id": sid,
                    }
                    self._save_locked(records)
                    return dict(records[safe_key])
            if row is None and len(records) >= MAX_RECORDS:
                raise EffectLedgerError("effect ledger is full — resolve or prune records first")
            records[safe_key] = {
                "state": STATE_ATTEMPTED, "task_id": tid, "step_id": sid,
                "attempt_at": _now_iso(), "commit_at": "", "reruns": 0,
                "result_digest": "", "result_head": "", "note": "",
            }
            self._save_locked(records)
            return dict(records[safe_key])

    def record_commit(self, key: str, result_text: str = "") -> dict[str, Any]:
        """يغلق الأثر كـمُطبَّق ويحفظ بصمة النتيجة — يستدعى بعد نجاح التنفيذ حصريًا."""
        safe_key = _valid_key(key)
        result = scrub_text(str(result_text or ""), max_chars=MAX_RESULT_HEAD_CHARS)
        digest = hashlib.sha256(str(result_text or "").encode("utf-8")).hexdigest()[:32]
        with self._lock:
            records = self._load_locked()
            row = records.get(safe_key)
            if row is None:
                raise EffectLedgerError(
                    f"effect {safe_key!r} was never attempted — protocol violation")
            if row["state"] == STATE_COMMITTED:
                if row.get("result_digest") == digest:
                    return dict(row)  # تكرار الـcommit بنفس النتيجة = لا أثر إضافي
                raise EffectLedgerError(
                    f"effect {safe_key!r} already committed with a different result")
            records[safe_key] = {
                **row, "state": STATE_COMMITTED, "commit_at": _now_iso(),
                "result_digest": digest, "result_head": result, "note": "",
            }
            self._save_locked(records)
            return dict(records[safe_key])

    def resolve_applied(self, key: str, result_text: str = "", note: str = "") -> dict[str, Any]:
        """مصالحة: أُثبت أن الأثر غير المحسوم طُبّق فعليًا — يُغلق committed بلا إعادة تنفيذ."""
        safe_key = _valid_key(key)
        result = scrub_text(str(result_text or ""), max_chars=MAX_RESULT_HEAD_CHARS)
        digest = hashlib.sha256(str(result_text or "").encode("utf-8")).hexdigest()[:32]
        safe_note = scrub_text(str(note or ""), max_chars=MAX_NOTE_CHARS)
        with self._lock:
            records = self._load_locked()
            row = records.get(safe_key)
            if row is None:
                raise EffectLedgerError(f"unknown effect key: {safe_key!r}")
            if row["state"] == STATE_COMMITTED:
                return dict(row)
            if row["state"] != STATE_ATTEMPTED:
                raise EffectLedgerError(
                    f"effect {safe_key!r} is {row['state']!r}, not an unresolved attempt")
            records[safe_key] = {
                **row, "state": STATE_COMMITTED, "commit_at": _now_iso(),
                "result_digest": digest, "result_head": result,
                "note": safe_note or "resolved as applied",
            }
            self._save_locked(records)
            return dict(records[safe_key])

    def resolve_unapplied(self, key: str, note: str = "") -> dict[str, Any]:
        """مصالحة: أُثبت أن الأثر غير المحسوم لم يطبق — تسمح بإعادة تنفيذ واحدة."""
        safe_key = _valid_key(key)
        safe_note = scrub_text(str(note or ""), max_chars=MAX_NOTE_CHARS)
        with self._lock:
            records = self._load_locked()
            row = records.get(safe_key)
            if row is None:
                raise EffectLedgerError(f"unknown effect key: {safe_key!r}")
            if row["state"] == STATE_RESOLVED_UNAPPLIED:
                return dict(row)
            if row["state"] != STATE_ATTEMPTED:
                raise EffectLedgerError(
                    f"effect {safe_key!r} is {row['state']!r}, not an unresolved attempt")
            records[safe_key] = {
                **row, "state": STATE_RESOLVED_UNAPPLIED,
                "note": safe_note or "resolved as not applied",
            }
            self._save_locked(records)
            return dict(records[safe_key])

    # --- القراءة ---------------------------------------------------------------
    def outcome(self, key: str) -> dict[str, Any] | None:
        """حالة مفتاح الأثر — المنفّذ يفحصها قبل أي تنفيذ خارجي."""
        safe_key = _valid_key(key)
        with self._lock:
            row = self._load_locked().get(safe_key)
            return dict(row) if row is not None else None

    def is_committed(self, key: str) -> bool:
        row = self.outcome(key)
        return bool(row and row.get("state") == STATE_COMMITTED)

    def unresolved(self) -> list[dict[str, Any]]:
        """الأثر غير المحسوم: attempted بلا commit — مرشح المصالحة بعد الانهيار."""
        with self._lock:
            rows = [dict(row) | {"key": key} for key, row in self._load_locked().items()
                    if row.get("state") == STATE_ATTEMPTED]
        rows.sort(key=lambda item: item.get("attempt_at", ""))
        return rows

    def stats(self) -> dict[str, int]:
        with self._lock:
            records = self._load_locked()
            return {
                "records": len(records),
                "committed": sum(1 for r in records.values() if r["state"] == STATE_COMMITTED),
                "attempted": sum(1 for r in records.values() if r["state"] == STATE_ATTEMPTED),
                "resolved_unapplied": sum(
                    1 for r in records.values() if r["state"] == STATE_RESOLVED_UNAPPLIED),
            }


__all__ = [
    "EffectLedger",
    "EffectLedgerError",
    "STATE_ATTEMPTED",
    "STATE_COMMITTED",
    "STATE_RESOLVED_UNAPPLIED",
    "MAX_RERUNS",
    "SCHEMA_VERSION",
]
