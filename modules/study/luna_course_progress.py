"""Persistent, privacy-conscious progress for browser-based course lecture scans."""
from __future__ import annotations

import hashlib
import json
import re
import threading
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

_DURATION_PATTERNS = (
    re.compile(r"(?<!\d)(?P<h>\d{1,2}):(?P<m>[0-5]\d):(?P<s>[0-5]\d)(?!\d)"),
    re.compile(r"(?<!\d)(?P<m>\d{1,3}):(?P<s>[0-5]\d)(?!\d)"),
)
_ISO_DURATION = re.compile(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", re.I)
_LOCAL_DURATION = re.compile(
    r"(?:(\d+)\s*(?:ساعة|ساعات|س|hours?|hrs?|hr|h))?\s*(?:و\s*)?"
    r"(?:(\d+)\s*(?:دقيقة|دقائق|د|minutes?|mins?|min|m))?\s*(?:و\s*)?"
    r"(?:(\d+)\s*(?:ثانية|ثواني|ث|seconds?|secs?|sec))?",
    re.I,
)


def parse_duration_seconds(value: Any) -> int | None:
    text = str(value or "").strip()
    if not text:
        return None
    iso = _ISO_DURATION.fullmatch(text)
    if iso:
        hours, minutes, seconds = (int(part or 0) for part in iso.groups())
        total = hours * 3600 + minutes * 60 + seconds
        return total if total > 0 else None
    for pattern in _DURATION_PATTERNS:
        match = pattern.search(text)
        if match:
            values = {key: int(number) for key, number in match.groupdict().items()}
            if "h" in values:
                total = values["h"] * 3600 + values["m"] * 60 + values["s"]
            else:
                total = values["m"] * 60 + values["s"]
            return total if total > 0 else None
    match = _LOCAL_DURATION.search(text)
    if match and any(match.groups()):
        hours, minutes, seconds = (int(part or 0) for part in match.groups())
        total = hours * 3600 + minutes * 60 + seconds
        return total if total > 0 else None
    return None


def format_duration(seconds: int | None) -> str:
    if seconds is None:
        return "غير متاحة"
    value = max(0, int(seconds))
    hours, remainder = divmod(value, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"


_SENSITIVE_QUERY_KEY = re.compile(
    r"(?:token|auth|session|password|passwd|secret|api[_-]?key|access[_-]?key|"
    r"signature|sig|jwt|csrf|xsrf|cookie|credential|code|state)",
    re.I,
)


def _safe_url(value: Any) -> str:
    """Keep route IDs needed by LMS links, but strip common credential parameters."""
    try:
        parts = urlsplit(str(value or ""))
        if parts.scheme not in {"http", "https"} or not parts.hostname or parts.username or parts.password:
            return ""
        query = [
            (key, item) for key, item in parse_qsl(parts.query, keep_blank_values=False)
            if not _SENSITIVE_QUERY_KEY.search(key)
        ]
        return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query, doseq=True), ""))
    except (TypeError, ValueError):
        return ""


def _course_key(name: str, url: str = "") -> str:
    basis = " ".join(str(name or "").casefold().split()) or _safe_url(url) or "course"
    return hashlib.sha256(basis.encode("utf-8", errors="replace")).hexdigest()[:24]


# Keep query parameters that commonly identify an actual course/lesson resource.
# Drop analytics and unstable client parameters so the same lecture is not counted twice.
_LECTURE_RESOURCE_QUERY_KEYS = {
    "id", "course", "courseid", "lesson", "lessonid", "lecture", "lectureid",
    "video", "videoid", "unit", "unitid", "chapter", "chapterid", "module",
    "moduleid", "content", "contentid", "item", "itemid", "resource",
    "resourceid", "page", "p", "section", "slug", "v",
}


def _lecture_identity(title: str, url: str, duration_seconds: int | None) -> str:
    normalized_title = " ".join(str(title or "").casefold().split())
    safe_url = _safe_url(url)
    if safe_url:
        parts = urlsplit(safe_url)
        structural = []
        for key, value in parse_qsl(parts.query, keep_blank_values=False):
            normalized_key = key.casefold().replace("_", "").replace("-", "")
            if normalized_key in _LECTURE_RESOURCE_QUERY_KEYS:
                structural.append((normalized_key, value))
        structural.sort()
        canonical_url = urlunsplit((
            parts.scheme.casefold(),
            parts.netloc.casefold(),
            parts.path.rstrip("/") or "/",
            urlencode(structural, doseq=True),
            "",
        ))
        return canonical_url + "|" + normalized_title
    return normalized_title + "|" + str(duration_seconds or "unknown")


class CourseProgressStore:
    """Atomic local checkpoint store. Stores titles, durations and public page URLs only."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._lock = threading.RLock()

    def _read(self) -> dict[str, Any]:
        try:
            value = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError):
            value = {}
        if not isinstance(value, dict):
            value = {}
        value.setdefault("version", 1)
        value.setdefault("courses", {})
        if not isinstance(value["courses"], dict):
            value["courses"] = {}
        return value

    def _write(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(self.path.suffix + ".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(self.path)

    def merge_page(
        self,
        course_name: str,
        page_url: str,
        page_title: str,
        entries: list[dict[str, Any]],
    ) -> dict[str, Any]:
        name = " ".join(str(course_name or page_title or "مقرر دراسي").split())[:180]
        safe_page = _safe_url(page_url)
        key = _course_key(name, safe_page)
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        with self._lock:
            data = self._read()
            course = data["courses"].setdefault(key, {
                "course_name": name,
                "source_url": safe_page,
                "lectures": [],
                "visited_pages": [],
                "status": "in_progress",
                "last_error": "",
                "updated_at": now,
            })
            if safe_page and safe_page not in course["visited_pages"]:
                course["visited_pages"].append(safe_page)
            if safe_page:
                course["source_url"] = course.get("source_url") or safe_page
            by_key = {}
            # Re-key older saved rows using the current canonical URL identity so
            # upgrading the store also merges duplicates created by tracking params.
            for item in course["lectures"]:
                if not isinstance(item, dict):
                    continue
                old_title = str(item.get("title") or item.get("name") or "").strip()
                old_url = _safe_url(item.get("url") or "")
                old_seconds = item.get("duration_seconds")
                try:
                    old_seconds = int(old_seconds) if old_seconds is not None else None
                except (TypeError, ValueError):
                    old_seconds = None
                if not old_title:
                    continue
                identity = _lecture_identity(old_title, old_url, old_seconds)
                item_key = hashlib.sha256(identity.encode("utf-8", errors="replace")).hexdigest()[:24]
                normalized_item = dict(item)
                normalized_item.update({"key": item_key, "title": old_title[:220], "url": old_url})
                existing = by_key.get(item_key)
                if existing is None or (
                    not existing.get("duration_seconds") and normalized_item.get("duration_seconds")
                ):
                    by_key[item_key] = normalized_item
            for raw in entries if isinstance(entries, list) else []:
                if not isinstance(raw, dict):
                    continue
                title = re.sub(r"\s+", " ", str(raw.get("title") or raw.get("name") or "")).strip()[:220]
                if not title:
                    continue
                item_url = _safe_url(raw.get("url") or raw.get("href") or "")
                label = str(raw.get("duration_label") or raw.get("duration") or "").strip()[:80]
                seconds = raw.get("duration_seconds")
                try:
                    seconds = int(seconds) if seconds is not None else parse_duration_seconds(label)
                except (TypeError, ValueError):
                    seconds = parse_duration_seconds(label)
                identity = _lecture_identity(
                    title, item_url, seconds if seconds and seconds > 0 else None
                )
                item_key = hashlib.sha256(identity.encode("utf-8", errors="replace")).hexdigest()[:24]
                by_key[item_key] = {
                    "key": item_key,
                    "title": title,
                    "url": item_url,
                    "duration_seconds": seconds if seconds and seconds > 0 else None,
                    "duration": format_duration(seconds if seconds and seconds > 0 else None),
                    "status": str(raw.get("status") or ("observed" if seconds else "duration_unavailable"))[:40],
                    "source_page": safe_page,
                }
            course["lectures"] = list(by_key.values())[:500]
            course["status"] = "in_progress"
            course["last_error"] = ""
            course["updated_at"] = now
            self._write(data)
            return self._summary(course)

    def mark(
        self,
        course_name: str,
        *,
        status: str = "in_progress",
        last_url: str = "",
        error: str = "",
    ) -> dict[str, Any]:
        name = " ".join(str(course_name or "مقرر دراسي").split())[:180]
        key = _course_key(name, last_url)
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        allowed = {"in_progress", "needs_user", "completed", "partial"}
        selected = status if status in allowed else "in_progress"
        with self._lock:
            data = self._read()
            course = data["courses"].setdefault(key, {
                "course_name": name, "source_url": _safe_url(last_url),
                "lectures": [], "visited_pages": [], "status": selected,
                "last_error": "", "updated_at": now,
            })
            safe_last = _safe_url(last_url)
            if safe_last:
                course["last_url"] = safe_last
            course["status"] = selected
            course["last_error"] = re.sub(r"\s+", " ", str(error or ""))[:300]
            course["updated_at"] = now
            self._write(data)
            return self._summary(course)

    def get(self, course_name: str) -> dict[str, Any] | None:
        key = _course_key(str(course_name or ""))
        with self._lock:
            course = self._read()["courses"].get(key)
            return self._summary(course) if isinstance(course, dict) else None

    def latest(self) -> list[dict[str, Any]]:
        with self._lock:
            courses = list(self._read()["courses"].values())
            courses.sort(key=lambda row: str(row.get("updated_at", "")), reverse=True)
            return [self._summary(row) for row in courses[:20] if isinstance(row, dict)]

    @staticmethod
    def _summary(course: dict[str, Any]) -> dict[str, Any]:
        lectures = [dict(item) for item in course.get("lectures", []) if isinstance(item, dict)]
        total_seconds = sum(int(item["duration_seconds"]) for item in lectures
                            if isinstance(item.get("duration_seconds"), int) and item["duration_seconds"] > 0)
        return {
            "course_name": course.get("course_name", "مقرر دراسي"),
            "status": course.get("status", "in_progress"),
            "lecture_count": len(lectures),
            "duration_count": sum(1 for item in lectures if item.get("duration_seconds")),
            "total_duration_seconds": total_seconds,
            "total_duration": format_duration(total_seconds) if total_seconds else "غير محسوبة",
            "last_error": course.get("last_error", ""),
            "last_url": course.get("last_url", ""),
            "visited_pages": list(course.get("visited_pages", [])),
            "lectures": lectures,
            "updated_at": course.get("updated_at", ""),
        }


__all__ = ["CourseProgressStore", "parse_duration_seconds", "format_duration"]
