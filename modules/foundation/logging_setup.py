# -*- coding: utf-8 -*-
"""سجلات منظمة — JSONL بأكواد أخطاء وإخفاء أسرار.

- `error_code`: معرّف قياسي 'CATEGORY_SUBCATEGORY' (مثال: PROVIDER_TIMEOUT) يظهر
  في كل سجل خطأ ليُبنى عليه فهرس تشخيص لاحقًا.
- `redact`: إخفاء قيم تبدو أسرارًا (مفاتيح API، توكنات) قبل كتابتها.
- الوضع الافتراضي: JSONL على stderr + ملف اختياري؛ بلا أي اعتماد خارجي.
"""
from __future__ import annotations

import io
import json
import logging
import re
import sys
import threading
from datetime import datetime, timezone

# أنماط أسرار شائعة تُخفى دائمًا قبل الكتابة.
_SECRET_PATTERNS = (
    re.compile(r'(sk-[A-Za-z0-9_\-]{8,})'),                      # OpenAI-style keys
    re.compile(r'(gsk_[A-Za-z0-9_\-]{8,})'),                     # Groq keys
    re.compile(r'(gh[pousr]_[A-Za-z0-9_]{8,})'),                 # GitHub tokens
    re.compile(r'(?i)(Bearer\s+)([A-Za-z0-9._\-]{8,})'),         # Authorization headers
    re.compile(r'(?i)((?:api[_-]?key|token|secret|password)\s*[=:]\s*)(["\']?)[^\s"\']+\2'),
)
_REDACTED = '[REDACTED]'

_ERROR_CODE_RE = re.compile(r'^[A-Z][A-Z0-9]+(_[A-Z0-9]+)+$')


def redact(text: str) -> str:
    """يخفي أنماط الأسرار المعروفة في نص سجل — يُطبق داخليًا على كل الرسائل."""
    out = text
    for pattern in _SECRET_PATTERNS:
        out = pattern.sub(lambda m: (m.group(1) + _REDACTED) if m.lastindex and m.lastindex >= 2
                          else _REDACTED, out)
    return out


def is_valid_error_code(code: str) -> bool:
    """أكواد الأخطاء: أحرف كبيرة وشرطات سفلية بجزأين فأكثر — PROVIDER_TIMEOUT."""
    return bool(_ERROR_CODE_RE.match(code or ''))


class StructuredLogger:
    """مُسجّل JSONL خيط-الآمن — مستويات logging القياسية + error_code اختياري."""

    def __init__(self, name: str, stream=None, path: str | None = None, level: int = logging.INFO):
        self.name = name
        self._lock = threading.Lock()
        self._stream = stream or sys.stderr
        self._path = path
        self._level = level
        self._file = None
        if path:
            self._file = io.open(path, 'a', encoding='utf-8')
        # فشل الكتابة ليس صامتًا: عدّاد مراقَب + تحذير مرة واحدة على stderr.
        # سجل تدقيق فاشل يجب ألا يُقرأ كمُدقَّق.
        self.write_failures = 0
        self._failure_warned = False

    def _write(self, record: dict) -> None:
        line = json.dumps(record, ensure_ascii=False, default=str)
        with self._lock:
            try:
                self._stream.write(line + '\n')
                self._stream.flush()
            except Exception:
                self.write_failures += 1
                self._warn_once('stream')
            if self._file is not None:
                try:
                    self._file.write(line + '\n')
                    self._file.flush()
                except Exception:
                    self.write_failures += 1
                    self._warn_once('file')

    def _warn_once(self, target: str) -> None:
        if self._failure_warned:
            return
        self._failure_warned = True
        try:
            print(f'[luna-logging] WARNING: {self.name}: {target} write failed '
                  f'(write_failures={self.write_failures}); audit records are NOT persisted.',
                  file=sys.stderr)
        except Exception:
            pass

    def _log(self, level: str, message: str, *, error_code: str = '', **fields) -> None:
        if logging.getLevelName(level.upper()) < self._level:
            return
        record = {
            'ts': datetime.now(timezone.utc).isoformat(),
            'level': level.upper(),
            'logger': self.name,
            'message': redact(str(message)),
        }
        if error_code:
            if not is_valid_error_code(error_code):
                raise ValueError(f'invalid error_code: {error_code!r} (expected LIKE_THIS_PATTERN)')
            record['error_code'] = error_code
        if fields:
            record['fields'] = {k: redact(str(v)) for k, v in fields.items()}
        self._write(record)

    def debug(self, message: str, **fields) -> None:
        self._log('debug', message, **fields)

    def info(self, message: str, **fields) -> None:
        self._log('info', message, **fields)

    def warning(self, message: str, **fields) -> None:
        self._log('warning', message, **fields)

    def error(self, message: str, error_code: str = '', **fields) -> None:
        self._log('error', message, error_code=error_code, **fields)

    def close(self) -> None:
        if self._file is not None:
            try:
                self._file.close()
            except Exception:
                pass
            self._file = None


_loggers: dict = {}
_loggers_lock = threading.Lock()


def get_logger(name: str, path: str | None = None, level: int = logging.INFO) -> StructuredLogger:
    """مُسجّل مشترك بالاسم (singleton لكل اسم) — path يُطبق عند أول إنشاء فقط."""
    with _loggers_lock:
        logger = _loggers.get(name)
        if logger is None:
            logger = StructuredLogger(name, path=path, level=level)
            _loggers[name] = logger
        return logger


def reset_loggers() -> None:
    """للاختبارات — يغلق وينظف السجلات المشتركة."""
    with _loggers_lock:
        for logger in _loggers.values():
            logger.close()
        _loggers.clear()
