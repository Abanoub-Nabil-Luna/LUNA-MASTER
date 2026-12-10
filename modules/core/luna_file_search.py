"""Safe local file discovery and text search for LUNA.

Reads only files under explicitly supplied user roots. No shell, indexing daemon,
network access, or execution of discovered content is performed.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Iterable

try:
    from lok_capabilities import DocumentReader
except Exception:  # Optional document parsers must not prevent filename search.
    DocumentReader = None

_ALLOWED_TEXT = {
    ".txt", ".md", ".py", ".js", ".ts", ".json", ".html", ".htm", ".css",
    ".xml", ".csv", ".log", ".ini", ".yaml", ".yml", ".sql", ".bat", ".cmd",
    ".java", ".cpp", ".c", ".h", ".cs", ".php", ".rb", ".go", ".rs", ".sh",
    ".toml", ".pdf", ".docx", ".pptx", ".xlsx", ".xlsm",
}
_IGNORED_DIRS = {
    ".git", ".venv", "venv", "env", "node_modules", "__pycache__", ".cache",
    "appdata", "windows", "program files", "program files (x86)", "system volume information",
    "study_data", "self_improvement_data", "generated_media", "logs", ".loky_backups",
    "credentials", "secrets", "private",
}
_BLOCKED_FILES = {
    ".env", ".env.local", ".env.production", "memory.json", "chat_history.json",
    "user_profile.json", "provider_selection.json", "integrations.json",
    "credentials.json", "secrets.json", "id_rsa", "id_ed25519",
}
_SENSITIVE_FILENAME = re.compile(
    r"(?:password|passwd|secret|credential|access[_-]?token|api[_-]?key|private[_-]?key|id_ed25519|id_rsa)",
    re.I,
)
_MAX_FILE_BYTES = 8 * 1024 * 1024
_MAX_FILES_SCANNED = 1200
_MAX_TEXT_CHARS = 120_000


def _normalize(value: str) -> str:
    value = str(value or "").casefold()
    value = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", value)
    for old, new in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ى", "ي"), ("ة", "ه")):
        value = value.replace(old, new)
    return re.sub(r"[^\w\s]", " ", value, flags=re.UNICODE).strip()


def _safe_roots(roots: Iterable[str | Path]) -> list[Path]:
    result = []
    for root in roots:
        try:
            path = Path(root).expanduser().resolve()
        except (OSError, RuntimeError, TypeError):
            continue
        if path.is_dir() and path not in result:
            result.append(path)
    return result


def _read_text(path: Path) -> str:
    if path.suffix.lower() in _ALLOWED_TEXT and path.suffix.lower() not in {
        ".pdf", ".docx", ".pptx", ".xlsx", ".xlsm"
    }:
        return path.read_text(encoding="utf-8", errors="replace")[:_MAX_TEXT_CHARS]
    if DocumentReader is None:
        return ""
    try:
        return DocumentReader.read(path, ocr_enabled=False)[:_MAX_TEXT_CHARS]
    except Exception:
        return ""


def _snippet(text: str, query: str, radius: int = 220) -> str:
    normalized = _normalize(text)
    tokens = [token for token in _normalize(query).split() if token]
    positions = [normalized.find(token) for token in tokens if normalized.find(token) >= 0]
    start = max(0, min(positions) - radius) if positions else 0
    return re.sub(r"\s+", " ", text[max(0, start):start + radius * 2]).strip()[:520]


def search_user_files(
    query: str,
    roots: Iterable[str | Path],
    *,
    limit: int = 15,
    max_files: int = _MAX_FILES_SCANNED,
    search_contents: bool = True,
) -> list[dict[str, str]]:
    """Search names first and supported document text second; return bounded matches."""
    clean_query = str(query or "").strip()
    tokens = [token for token in _normalize(clean_query).split() if len(token) > 1]
    if not tokens:
        return []
    limit = max(1, min(int(limit), 30))
    max_files = max(1, min(int(max_files), _MAX_FILES_SCANNED))
    matches: list[dict[str, str]] = []
    seen: set[str] = set()
    scanned = 0
    for root in _safe_roots(roots):
        for current, dirs, names in os.walk(root, followlinks=False):
            current_path = Path(current)
            dirs[:] = [
                name for name in dirs
                if name.casefold() not in _IGNORED_DIRS
                and not name.startswith(".")
                and not (current_path / name).is_symlink()
            ]
            for name in names:
                path = current_path / name
                if path.is_symlink() or name.casefold() in _BLOCKED_FILES or _SENSITIVE_FILENAME.search(name):
                    continue
                try:
                    resolved = path.resolve()
                    if root != resolved and root not in resolved.parents:
                        continue
                    size = path.stat().st_size
                except (OSError, RuntimeError):
                    continue
                if not path.is_file() or size > _MAX_FILE_BYTES:
                    continue
                scanned += 1
                if scanned > max_files:
                    return matches
                path_key = str(resolved).casefold()
                if path_key in seen:
                    continue
                seen.add(path_key)
                normalized_name = _normalize(name)
                name_match = all(token in normalized_name for token in tokens)
                if name_match:
                    matches.append({
                        "path": str(resolved),
                        "name": name,
                        "match_type": "اسم الملف",
                        "snippet": "",
                    })
                elif search_contents and path.suffix.lower() in _ALLOWED_TEXT:
                    content = _read_text(path)
                    normalized_content = _normalize(content)
                    if content and all(token in normalized_content for token in tokens):
                        matches.append({
                            "path": str(resolved),
                            "name": name,
                            "match_type": "محتوى الملف",
                            "snippet": _snippet(content, clean_query),
                        })
                if len(matches) >= limit:
                    return matches
    return matches


__all__ = ["search_user_files"]
