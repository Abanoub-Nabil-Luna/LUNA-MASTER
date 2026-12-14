from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "ui"))

from composer_chip_state import ComposerChipState  # noqa: E402


def test_memory_toggle_is_per_message_and_non_destructive():
    state = ComposerChipState(memory_default=True)
    assert state.for_message() == {"memory": True, "team": False}
    assert state.toggle_memory() is False
    assert state.for_message()["memory"] is False
    assert state.toggle_memory() is True


def test_team_resets_after_send_only():
    state = ComposerChipState()
    state.toggle_team()
    assert state.for_message()["team"] is True
    state.after_send()
    assert state.for_message() == {"memory": True, "team": False}


def test_memory_payload_flags_conflicts_and_superseded():
    state = ComposerChipState()
    payload = state.build_memory_payload([
        {"text": "قررنا استخدام SQLite", "source_session": "s1", "date": "2026-12-01T10:00"},
        {"text": "السعر 100", "source_session": "s1", "conflict": True},
        {"text": "الخطة القديمة", "source_session": "s2", "superseded": True},
        "غير قاموس يتجاهل",
        {"text": ""},
    ])
    assert payload["enabled"] is True
    assert len(payload["items"]) == 3
    assert len(payload["conflicts"]) == 1 and len(payload["superseded"]) == 1
    assert payload["sources"] == ["s1", "s2"]


def test_memory_disabled_shows_honest_summary():
    state = ComposerChipState(memory_default=True)
    state.toggle_memory()
    payload = state.build_memory_payload([{"text": "س", "source_session": "s1"}])
    text = ComposerChipState.format_memory_summary(payload)
    assert "معطّلة لهذه الرسالة فقط" in text
    assert "حذف" in text


def test_memory_summary_lists_sources_and_conflicts():
    state = ComposerChipState()
    payload = state.build_memory_payload([
        {"text": "استخدام SQLite للتخزين", "source_session": "جلسة التصميم",
         "date": "2026-12-10T09:30"},
        {"text": "الحد الأقصى 100", "source_session": "جلسة المراجعة", "conflict": True},
    ])
    text = ComposerChipState.format_memory_summary(payload)
    assert "جلسة التصميم" in text and "2026-12-10T09:30" in text
    assert "متعارضة" in text


def test_team_summary_shows_roles_states_and_review():
    text = ComposerChipState.format_team_summary({
        "id": "team-abc", "status": "awaiting_review",
        "tasks": [{"role": "researcher", "state": "completed", "depends_on": []},
                  {"role": "coder", "state": "queued", "depends_on": ["x"]}],
        "review_output": "النتائج متسقة",
    })
    assert "team-abc" in text and "researcher" in text and "queued" in text
    assert "المراجعة: النتائج متسقة" in text
    assert ComposerChipState.format_team_summary({}) == "لا يوجد فريق نشط."


def test_provider_summary_reflects_privacy_mode():
    availability = {"allow_cloud": False, "roles": [
        {"role": "researcher", "purpose": "team_researcher", "provider": "ollama", "ready": False},
        {"role": "analyst", "purpose": "team_analyst", "provider": "ollama", "ready": False},
    ]}
    text = ComposerChipState.format_providers(availability)
    assert "وضع الخصوصية" in text and "غير جاهز" in text
