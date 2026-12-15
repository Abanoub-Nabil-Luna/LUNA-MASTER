from __future__ import annotations

import os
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


def _tree_has_reparse_points(path: Path) -> bool:
    """Detect links/junctions in a backup tree without following them."""
    if has_reparse_component(path):
        return True
    try:
        for current, directories, files in os.walk(path, followlinks=False):
            parent = Path(current)
            for name in (*directories, *files):
                if has_reparse_component(parent / name):
                    return True
    except OSError:
        return True
    return False


def _dir_size(path: Path) -> int:
    if _tree_has_reparse_points(path):
        raise OSError("Refusing to size a backup source containing redirected paths.")
    total = 0
    for current, _directories, files in os.walk(path, followlinks=False):
        parent = Path(current)
        for name in files:
            item = parent / name
            if has_reparse_component(item):
                raise OSError("Refusing to size a backup source containing redirected paths.")
            total += item.stat().st_size
    return total


def daily_backup(base_dir: str | Path, keep_days: int = 10) -> Path | None:
    """Copy a bounded set of local data without following symlinks or junctions."""
    if isinstance(keep_days, bool) or not isinstance(keep_days, int) or keep_days < 1:
        raise ValueError("keep_days must be a positive integer.")

    base = Path(base_dir)
    root = base / "backups"
    target = root / f"{datetime.now():%Y%m%d}"

    if _tree_has_reparse_points(base):
        return None
    if has_reparse_component(root) or has_reparse_component(target):
        return None
    if target.exists():
        return None

    items = []
    for name in BACKUP_FILES:
        source = base / name
        if has_reparse_component(source):
            return None
        if source.is_file():
            items.append(source)

    directories = []
    for name in BACKUP_DIRS:
        source = base / name
        if has_reparse_component(source):
            return None
        if source.is_dir():
            directories.append(source)

    if not items and not directories:
        return None

    try:
        total_bytes = sum(item.stat().st_size for item in items)
        total_bytes += sum(_dir_size(directory) for directory in directories)
    except OSError:
        return None
    if total_bytes > MAX_BACKUP_BYTES:
        return None

    try:
        root.mkdir(parents=True, exist_ok=True)
        if has_reparse_component(root) or has_reparse_component(target):
            return None
        target.mkdir(parents=False, exist_ok=False)

        for source in items:
            if has_reparse_component(source):
                raise OSError("Backup source changed to a redirected path.")
            shutil.copy2(source, target / source.name, follow_symlinks=False)

        for source in directories:
            if _tree_has_reparse_points(source):
                raise OSError("Backup directory contains a redirected path.")
            shutil.copytree(source, target / source.name, symlinks=True)

        # A link introduced during copying is preserved, never traversed, and
        # causes the partial backup to be discarded.
        if _tree_has_reparse_points(target):
            raise OSError("Backup target contains a redirected path.")

    except OSError:
        if target.exists() and not has_reparse_component(target):
            shutil.rmtree(target, ignore_errors=True)
        return None

    # Retention only deletes real directories below the verified backup root.
    try:
        old = []
        for candidate in root.iterdir():
            if has_reparse_component(candidate):
                continue
            if candidate.is_dir() and candidate.name.isdigit():
                old.append(candidate)
        old.sort()
        for stale in old[:-keep_days]:
            if not has_reparse_component(stale):
                shutil.rmtree(stale, ignore_errors=True)
    except OSError:
        pass
    return target
