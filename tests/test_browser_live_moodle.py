"""Opt-in live browser smoke test against the public Moodle Mount Orange demo.

Run with:
    LUNA_BROWSER_LIVE_E2E=1 python -m pytest -q -s tests/test_browser_live_moodle.py

This test uses VEIO's real Playwright browser agent, a temporary isolated profile,
and a public guest course. It never submits forms, plays videos, or changes progress.
"""
from __future__ import annotations

import json
import os
import re

import pytest

from loky_browser_agent import LUNABrowserAgent


MOODLE_COURSE_URL = "https://school.moodledemo.net/course/view.php?id=66"
COURSE_NAME = "Digital Literacy"
_ACTIVITY_RE = re.compile(
    r"video|youtube|lecture|lesson|chapter|محاضرة|درس|فيديو|وحدة",
    re.IGNORECASE,
)


@pytest.mark.skipif(
    os.environ.get("LUNA_BROWSER_LIVE_E2E") != "1",
    reason="Set LUNA_BROWSER_LIVE_E2E=1 to run the external live Moodle test.",
)
def test_real_moodle_course_can_be_opened_and_scanned_read_only(tmp_path):
    """Exercise navigation, DOM extraction, and course scanning on a real LMS."""
    agent = LUNABrowserAgent(
        # The no-op authorizer is deliberately test-only. Production tool calls
        # continue to require VEIO's central permission gate and user approval.
        authorize=lambda _tool_name, _description: None,
        profile_dir=tmp_path / "veio-live-moodle-profile",
        headless=True,
    )
    try:
        opened = agent.open_page(MOODLE_COURSE_URL)
        assert "HTTP: 200" in opened, opened[:1200]
        assert COURSE_NAME.casefold() in opened.casefold(), opened[:1200]

        page_data = json.loads(agent.collect_lecture_page())
        assert COURSE_NAME.casefold() in str(page_data.get("page_title", "")).casefold()
        entries = page_data.get("entries")
        assert isinstance(entries, list) and entries, page_data
        course_activities = [
            item for item in entries
            if _ACTIVITY_RE.search(str(item.get("title", "")))
        ]
        assert course_activities, {
            "page_title": page_data.get("page_title"),
            "entry_titles": [item.get("title") for item in entries[:30]],
        }

        # The public demo page exposes this timed video activity directly in its
        # course listing. Verify extraction on the live DOM before opening details.
        timed_activities = [
            item for item in course_activities
            if int(item.get("duration_seconds") or 0) >= 60
        ]
        assert any(int(item.get("duration_seconds") or 0) == 17 * 60 for item in timed_activities), {
            "timed_activities": timed_activities,
            "course_activities": course_activities,
        }

        # Scan enough of the real course to reach the timed video listed under
        # Extra resources. If an individual activity later requires login, VEIO
        # must stop safely and report it rather than trying to bypass the gate.
        scan = json.loads(agent.scan_course(COURSE_NAME, max_lectures=24))
        assert scan.get("pages_scanned", 0) >= 1, scan
        assert scan.get("lecture_count", 0) >= 1, scan
        assert isinstance(scan.get("needs_user"), bool), scan
        scanned_titles = [str(item.get("title", "")) for item in scan.get("lectures", [])]
        if scan.get("needs_user"):
            assert any(
                "تسجيل دخول" in warning or "تحقق" in warning
                for warning in scan.get("warnings", [])
            ), scan
        else:
            assert scan.get("duration_count", 0) >= 1, scan
        print(
            "LIVE_MOODLE_RESULT="
            + json.dumps(
                {
                    "course": scan.get("course_name"),
                    "pages_scanned": scan.get("pages_scanned"),
                    "lecture_count": scan.get("lecture_count"),
                    "duration_count": scan.get("duration_count"),
                    "sample_titles": scanned_titles[:5],
                    "complete": scan.get("complete"),
                    "warnings": scan.get("warnings", [])[:5],
                },
                ensure_ascii=False,
            )
        )
    finally:
        agent.close()
