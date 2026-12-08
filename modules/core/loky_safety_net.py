from __future__ import annotations

import re
import shutil
import sys
import threading
import traceback
from datetime import datetime
from pathlib import Path

MAX_LOG_BYTES = 1_000_000
BACKUP_FILES = ("chat_history.json", "lok_config.json", "knowledge.json", "group_features.json",
                "improvement_suggestions.json", "learning_sources.json")
BACKUP_DIRS = ("lok_data", "study_data")
MAX_BACKUP_BYTES = 150 * 1024 * 1024
MAX_LOG_ENTRY_CHARS = 100_000

_SENSITIVE_LOG_KEYS = (
    r"api[-_]?key|access[-_]?token|refresh[-_]?token|token|secret|password|"
    r"passwd|authorization|cookie|session|client[-_]?secret|private[-_]?key"
)
_SECRET_ASSIGNMENT_RE = re.compile(
    rf"(?i)\b({_SENSITIVE_LOG_KEYS})\b(\s*[:=]\s*)"
    r"(?:\"([^\"\r\n]*)\"|'([^'\r\n]*)'|([^\s,;&\"']+))"
)
_JSON_SECRET_VALUE_RE = re.compile(
    rf'(?i)("(?:{_SENSITIVE_LOG_KEYS})"\s*:\s*)"((?:\\.|[^"\\])*)"'
)
_QUERY_SECRET_RE = re.compile(
    rf"(?i)([?&](?:{_SENSITIVE_LOG_KEYS})=)[^&#\s\"'<>]+"
)
_BEARER_RE = re.compile(r"(?i)\b(Bearer|Basic)\s+[A-Za-z0-9._~+/=-]+")
_URL_USERINFO_RE = re.compile(r"(?i)\b(https?://)[^\s/@:]+:[^\s/@]+@")
_PRIVATE_KEY_RE = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----",
    re.DOTALL,
)
_KNOWN_TOKEN_RE = re.compile(
    r"\b(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16})\b"
)


def sanitize_log_text(value: object, max_chars: int = MAX_LOG_ENTRY_CHARS) -> str:
    """Redact common credentials/tokens before text is written to persistent logs."""
    text = str(value or "")
    text = _PRIVATE_KEY_RE.sub("[redacted private key]", text)
    # Redact bearer/basic pairs before generic key=value matching so the
    # scheme and its complete credential cannot be split by whitespace.
    text = _BEARER_RE.sub(r"\1 [redacted]", text)
    text = _SECRET_ASSIGNMENT_RE.sub(
        lambda match: f"{match.group(1)}{match.group(2)}[redacted]",
        text,
    )
    text = _JSON_SECRET_VALUE_RE.sub(
        lambda match: match.group(1) + '"[redacted]"',
        text,
    )
    text = _QUERY_SECRET_RE.sub(r"\1[redacted]", text)
    text = _URL_USERINFO_RE.sub(r"\1[redacted]@", text)
    text = _KNOWN_TOKEN_RE.sub("[redacted token]", text)
    limit = max(0, int(max_chars))
    marker = "\n[log entry truncated]"
    if len(text) > limit:
        if limit <= len(marker):
            return marker[:limit]
        text = text[:limit - len(marker)] + marker
    return text


def _log_path(log_dir: Path) -> Path:
    log_dir.mkdir(parents=True, exist_ok=True)
    path = log_dir / "loky_errors.log"
    try:
        if path.exists() and path.stat().st_size > MAX_LOG_BYTES:
            path.replace(log_dir / "loky_errors.1.log")  # keep one old copy
    except OSError:
        pass
    return path


def write_error(log_dir: str | Path, where: str, exc_type, exc, tb) -> None:
    try:
        text = sanitize_log_text("".join(traceback.format_exception(exc_type, exc, tb)))
        safe_where = sanitize_log_text(where, max_chars=160).replace("\n", " ")
        with _log_path(Path(log_dir)).open("a", encoding="utf-8") as fh:
            fh.write(f"\n=== {datetime.now():%Y-%m-%d %H:%M:%S} • {safe_where} ===\n{text}")
    except Exception:
        pass  # logging must never raise


def install_excepthook(log_dir: str | Path) -> None:
    """Log uncaught exceptions (main thread and worker threads), then keep default behavior."""
    previous = sys.excepthook

    def hook(exc_type, exc, tb):
        write_error(log_dir, "main", exc_type, exc, tb)
        previous(exc_type, exc, tb)

    sys.excepthook = hook
    if hasattr(threading, "excepthook"):
        previous_thread = threading.excepthook

        def thread_hook(args):
            write_error(log_dir, f"thread:{getattr(args.thread, 'name', '?')}",
                        args.exc_type, args.exc_value, args.exc_traceback)
            previous_thread(args)

        threading.excepthook = thread_hook

    # قرار المالك D-06/3 (الحذف الأسرع): مسح الاحتفاظ عند الإقلاع —
    # سجلات 7 أيام + محو تسجيلات الجلسات المغلقة (agent_*.jsonl من التشغيل السابق).
    # معزول تمامًا عن الإقلاع: أي خطأ يُبتلع ولا يمنع تشغيل التطبيق.
    try:
        from luna_retention import startup_sweep
        startup_sweep(Path(log_dir).parent)
    except Exception:
        pass  # الاحتفاظ لا يرفع أبدًا


def read_error_log(log_dir: str | Path, lines: int = 40) -> str:
    path = Path(log_dir) / "loky_errors.log"
    if not path.is_file():
        return "لا توجد أخطاء مسجّلة."
    text = path.read_text(encoding="utf-8", errors="replace").splitlines()
    # Historical logs may predate redaction; sanitize at display time as well.
    recent = sanitize_log_text("\n".join(text[-max(1, int(lines)):]))
    return "آخر الأخطاء المسجّلة:\n" + recent


def _dir_size(path: Path) -> int:
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def daily_backup(base_dir: str | Path, keep_days: int = 10) -> Path | None:
    """Copy chat history, settings and study data once per day into backups/YYYYMMDD. Keeps the last N."""
    base = Path(base_dir)
    root = base / "backups"
    target = root / f"{datetime.now():%Y%m%d}"
    if target.exists():
        return None  # already done today
    items = [base / n for n in BACKUP_FILES if (base / n).is_file()]
    dirs = [base / d for d in BACKUP_DIRS if (base / d).is_dir()]
    if not items and not dirs:
        return None
    if sum(f.stat().st_size for f in items) + sum(_dir_size(d) for d in dirs) > MAX_BACKUP_BYTES:
        return None  # too big: skip instead of filling the disk
    target.mkdir(parents=True)
    for f in items:
        shutil.copy2(f, target / f.name)
    for d in dirs:
        shutil.copytree(d, target / d.name, dirs_exist_ok=True)
    old = sorted(p for p in root.iterdir() if p.is_dir() and p.name.isdigit())
    for stale in old[:-keep_days]:
        shutil.rmtree(stale, ignore_errors=True)
    return target
