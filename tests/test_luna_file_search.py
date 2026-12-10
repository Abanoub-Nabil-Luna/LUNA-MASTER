from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

from luna_file_search import search_user_files  # noqa: E402


def test_search_finds_file_names_and_supported_text_content(tmp_path):
    root = tmp_path / "Documents"
    root.mkdir()
    (root / "خطة المذاكرة.txt").write_text("جدول محاضرات الفيزياء والتفاضل", encoding="utf-8")
    (root / "notes.md").write_text("راجع قانون نيوتن الثاني قبل الامتحان", encoding="utf-8")

    name_hits = search_user_files("خطة المذاكرة", [root])
    content_hits = search_user_files("قانون نيوتن", [root])

    assert len(name_hits) == 1
    assert name_hits[0]["match_type"] == "اسم الملف"
    assert len(content_hits) == 1
    assert content_hits[0]["match_type"] == "محتوى الملف"
    assert "قانون نيوتن" in content_hits[0]["snippet"]


def test_search_normalizes_arabic_diacritics_and_letter_variants(tmp_path):
    root = tmp_path / "Documents"
    root.mkdir()
    (root / "ملاحظات.txt").write_text("المُحاضَرَةُ الرّابعة عن الطاقة", encoding="utf-8")

    hits = search_user_files("المحاضره الرابعه", [root])
    assert len(hits) == 1
    assert hits[0]["name"] == "ملاحظات.txt"


def test_search_never_returns_secrets_or_ignored_application_folders(tmp_path):
    root = tmp_path / "Documents"
    root.mkdir()
    (root / "credentials.json").write_text("private account data", encoding="utf-8")
    (root / "api_key_notes.txt").write_text("private account data", encoding="utf-8")
    (root / ".env").write_text("private account data", encoding="utf-8")
    (root / "normal.txt").write_text("public study note", encoding="utf-8")
    ignored = root / "study_data"
    ignored.mkdir()
    (ignored / "secret-study.txt").write_text("private account data", encoding="utf-8")

    hits = search_user_files("private account data", [root])
    returned = {item["name"] for item in hits}
    assert returned.isdisjoint({"credentials.json", "api_key_notes.txt", ".env", "secret-study.txt"})
    assert "normal.txt" not in returned


def test_search_does_not_follow_file_or_directory_symlinks(tmp_path):
    root = tmp_path / "Documents"
    outside = tmp_path / "Outside"
    root.mkdir()
    outside.mkdir()
    secret = outside / "outside-note.txt"
    secret.write_text("study token phrase", encoding="utf-8")

    linked_file = root / "linked.txt"
    linked_dir = root / "linked-folder"
    try:
        linked_file.symlink_to(secret)
        linked_dir.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Symlinks are unavailable in this environment")

    hits = search_user_files("study token phrase", [root])
    assert hits == []


def test_search_respects_result_limit_and_empty_queries(tmp_path):
    root = tmp_path / "Documents"
    root.mkdir()
    for index in range(5):
        (root / f"lecture-{index}.txt").write_text(f"biology cell {index}", encoding="utf-8")

    assert search_user_files("   ", [root]) == []
    assert len(search_user_files("biology cell", [root], limit=2)) == 2
