"""Small, local, secret-scrubbing error log for LOKY."""
from __future__ import annotations

import threading
from datetime import datetime
from pathlib import Path

from modules.foundation.secrets import SECRET_ASSIGNMENT_PATTERN, TOKEN_PATTERNS, scrub_text

# علامات محلية محفوظة للتوافق مع سجلات وتقارير سابقة؛ ما عداها يُنظَّف
# بخط الأنابيب المركزي (أوسع: يغطي عتبات أقصر وأنماطًا إضافية).
_TOKEN_MARKERS = {
    'openai_or_compatible_key': '[HIDDEN_OPENAI_KEY]',
    'google_api_key': '[HIDDEN_GOOGLE_KEY]',
}


class ErrorLog:
    def __init__(self, project_dir: str | Path, max_bytes: int = 1_000_000):
        self.path = Path(project_dir).resolve() / "logs" / "loky_errors.log"
        self.max_bytes = max(100_000, int(max_bytes))
        self._lock = threading.RLock()

    @staticmethod
    def _clean(value: object) -> str:
        text = str(value or "")
        text = SECRET_ASSIGNMENT_PATTERN.sub(lambda m: f"{m.group(1)}=[HIDDEN]", text)
        for name, pattern in TOKEN_PATTERNS:
            marker = _TOKEN_MARKERS.get(name)
            if marker:
                text = pattern.sub(marker, text)
        text = scrub_text(text, replacement="[HIDDEN]")
        return text[:1200].replace("\x00", "")

    def record(self, component: str, error: object, *, detail: str = "") -> Path:
        message = self._clean(error)
        extra = self._clean(detail)
        row = (f"[{datetime.now().astimezone().isoformat(timespec='seconds')}] "
               f"[{self._clean(component)[:80]}] {message}" + (f" | {extra}" if extra else "") + "\n")
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            try:
                if self.path.exists() and self.path.stat().st_size + len(row.encode("utf-8")) > self.max_bytes:
                    backup = self.path.with_suffix(".log.1")
                    backup.unlink(missing_ok=True)
                    self.path.replace(backup)
            except OSError:
                pass
            with self.path.open("a", encoding="utf-8") as stream:
                stream.write(row)
        return self.path

    def tail(self, limit: int = 20) -> str:
        limit = max(1, min(int(limit), 100))
        try:
            lines = self.path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return "سجل الأخطاء فارغ."
        if not lines:
            return "سجل الأخطاء فارغ."
        return "\n".join(lines[-limit:])

    def clear(self) -> bool:
        with self._lock:
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self.path.write_text("", encoding="utf-8")
                self.path.with_suffix(".log.1").unlink(missing_ok=True)
                return True
            except OSError:
                return False
