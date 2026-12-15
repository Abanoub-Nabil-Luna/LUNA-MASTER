from __future__ import annotations

import shutil
import sys
import threading
import traceback
from datetime import datetime
from pathlib import Path

from modules.foundation.path_safety import has_reparse_component

MAX_LOG_BYTES = 1_000_000
BACKUP_FILES = ("chat_history.json", "lok_config.json", "knowledge.json", "group_features.json",
                "improvement_suggestions.json", "learning_sources.json")
BACKUP_DIRS = ("lok_data", "study_data")
MAX_BACKUP_BYTES = 150 * 1024 * 1024
MAX_LOG_ENTRY_CHARS = 100_000



def sanitize_log_text(value: object, max_chars: int = MAX_LOG_ENTRY_CHARS) -> str:
    """Redact common credentials/tokens before text is written to persistent logs.

    التنظيف نفسه مفوَّض للمصدر المركزي (modules.foundation.secrets — المرحلة 2)
    بنفس الترتيب والأقنعة المثبتة سابقًا هنا، مع تغطية أوسع (gsk_/AIza/xox).
    """
    try:
        from modules.foundation.secrets import scrub_text
    except Exception:
        # Never write unredacted text when the canonical scrubber is unavailable.
        return "[REDACTION_UNAVAILABLE]"[: max(0, int(max_chars))]
    return scrub_text(str(value or ""), max_chars=max_chars)


def _log_path(log_dir: Path) -> Path:
    path = log_dir / "loky_errors.log"
    if has_reparse_component(path):
        raise OSError("Refusing redirected error-log path.")
    log_dir.mkdir(parents=True, exist_ok=True)
    if has_reparse_component(path):
        raise OSError("Refusing redirected error-log path.")
    if path.exists() and path.stat().st_size > MAX_LOG_BYTES:
        rotated = log_dir / "loky_errors.1.log"
        if has_reparse_component(rotated):
            raise OSError("Refusing redirected rotated error-log path.")
        path.replace(rotated)  # keep one old copy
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
    try:
        if has_reparse_component(path) or not path.is_file():
            return "لا توجد أخطاء مسجّلة."
        text = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return "لا توجد أخطاء مسجّلة."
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
