from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "study"))

from luna_course_progress import CourseProgressStore, format_duration, parse_duration_seconds


def test_parse_duration_formats():
    assert parse_duration_seconds("01:02:03") == 3723
    assert parse_duration_seconds("12:34") == 754
    assert parse_duration_seconds("1 ساعة و 20 دقيقة") == 4800
    assert parse_duration_seconds("PT1H2M3S") == 3723
    assert format_duration(3723) == "1:02:03"
    assert format_duration(None) == "غير متاحة"


def test_merge_pages_deduplicates_and_persists(tmp_path):
    store = CourseProgressStore(tmp_path / "courses.json")
    first = store.merge_page("فيزياء", "https://learn.example.com/course?id=1", "قائمة", [
        {"title": "المحاضرة الأولى", "url": "https://learn.example.com/lesson/1?token=secret", "duration": "35:20"},
        {"title": "المحاضرة الثانية", "duration_seconds": 2800},
    ])
    assert first["lecture_count"] == 2
    assert first["duration_count"] == 2
    assert first["total_duration_seconds"] == 4920

    second = store.merge_page("فيزياء", "https://learn.example.com/course?page=2", "صفحة 2", [
        {"title": "المحاضرة الأولى", "url": "https://learn.example.com/lesson/1?x=2", "duration": "35:20"},
        {"title": "المحاضرة الثالثة", "url": "https://learn.example.com/lesson/3"},
    ])
    assert second["lecture_count"] == 3
    assert second["duration_count"] == 2
    assert len(second["visited_pages"]) == 2
    reloaded = CourseProgressStore(tmp_path / "courses.json")
    assert reloaded.get("فيزياء")["lecture_count"] == 3
    assert "token=secret" not in str((tmp_path / "courses.json").read_text(encoding="utf-8"))


def test_blocked_task_can_resume_without_losing_collected_lectures(tmp_path):
    store = CourseProgressStore(tmp_path / "courses.json")
    store.merge_page("رياضيات", "https://school.example.com/course", "رياضيات", [
        {"title": "المحاضرة 1", "duration": "10:00"},
    ])
    blocked = store.mark("رياضيات", status="needs_user", last_url="https://school.example.com/lesson/2",
                         error="الجلسة انتهت")
    assert blocked["status"] == "needs_user"
    assert blocked["lecture_count"] == 1
    resumed = store.mark("رياضيات", status="in_progress")
    assert resumed["lecture_count"] == 1


def test_lecture_dedup_ignores_tracking_query_but_keeps_resource_ids(tmp_path):
    store = CourseProgressStore(tmp_path / "courses.json")
    first = store.merge_page("فيزياء", "https://school.example.com/course?id=1", "قائمة", [
        {"title": "المحاضرة الأولى", "url": "https://school.example.com/lesson/1?utm_source=mail", "duration": "35:20"},
        {"title": "المحاضرة الثانية", "url": "https://school.example.com/watch?id=22", "duration": "20:00"},
    ])
    second = store.merge_page("فيزياء", "https://school.example.com/course?id=1&page=2", "صفحة 2", [
        {"title": "المحاضرة الأولى", "url": "https://school.example.com/lesson/1?x=2&fbclid=abc", "duration": "35:20"},
        {"title": "المحاضرة الثانية", "url": "https://school.example.com/watch?id=23", "duration": "21:00"},
    ])

    assert first["lecture_count"] == 2
    assert second["lecture_count"] == 3
    assert second["duration_count"] == 3
    assert len(second["visited_pages"]) == 2
    durations = {item["title"]: item["duration_seconds"] for item in second["lectures"]}
    assert durations["المحاضرة الأولى"] == 2120
    assert durations["المحاضرة الثانية"] in {1200, 1260}


def test_existing_tracking_url_duplicates_are_migrated_on_next_merge(tmp_path):
    store = CourseProgressStore(tmp_path / "courses.json")
    initial = store.merge_page("كيمياء", "https://school.example.com/course", "كيمياء", [
        {"title": "المحاضرة الأولى", "url": "https://school.example.com/lesson/1?x=one", "duration": "12:00"},
    ])
    data = store._read()
    course = next(iter(data["courses"].values()))
    course["lectures"] = [
        {
            "key": "legacy-key-one",
            "title": "المحاضرة الأولى",
            "url": "https://school.example.com/lesson/1?x=one",
            "duration_seconds": 720,
            "duration": "12:00",
        },
        {
            "key": "legacy-key-two",
            "title": "المحاضرة الأولى",
            "url": "https://school.example.com/lesson/1?x=two",
            "duration_seconds": 720,
            "duration": "12:00",
        },
    ]
    store._write(data)

    migrated = store.merge_page("كيمياء", "https://school.example.com/course?page=2", "صفحة 2", [
        {"title": "المحاضرة الأولى", "url": "https://school.example.com/lesson/1?utm_campaign=mail", "duration": "12:00"},
    ])

    assert migrated["lecture_count"] == 1
    assert migrated["duration_count"] == 1
