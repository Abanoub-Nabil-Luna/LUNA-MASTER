from datetime import datetime

from luna_design.message_meta import format_time, reveal_steps, stamp
from luna_design import glass
from modules.ui.projects_model import (
    card_model, filter_projects, grid_columns, parse_tags, validate_name,
)


def test_timestamp_helpers_are_backward_compatible_and_localized():
    now = datetime(2026, 12, 16, 14, 7, 0)
    assert stamp(now) == "2026-12-16T14:07:00"
    assert format_time("2026-12-16T14:07:00", rtl=True, now=now) == "٢:٠٧ م"
    assert format_time("2026-12-16T14:07:00", rtl=False, now=now) == "2:07 PM"
    assert format_time("", rtl=True, now=now) == ""


def test_reveal_steps_are_monotonic_end_at_text_length_and_keep_fences_whole():
    fence = chr(96) * 3
    text = "A useful paragraph with enough content to animate.\n" + fence + "python\nprint('safe')\n" + fence
    steps = reveal_steps(text, target_ms=600, frame_ms=24, min_chars=20)
    assert steps[-1] == len(text)
    assert steps == sorted(set(steps))
    for end in steps[:-1]:
        assert text[:end].count(fence) % 2 == 0


def test_project_filter_search_status_and_order():
    rows = [
        {"id": "old", "name": "Alpha", "status": "active", "updated_at": "2026-12-01T00:00:00"},
        {"id": "paused", "name": "Beta", "status": "paused", "updated_at": "2026-12-15T00:00:00"},
        {"id": "new", "name": "Alpha Work", "status": "active", "updated_at": "2026-12-15T10:00:00"},
    ]
    assert [p["id"] for p in filter_projects(rows, "alpha", "all")] == ["new", "old"]
    assert [p["id"] for p in filter_projects(rows, status="paused")] == ["paused"]


def test_project_card_model_limits_tags_and_description():
    project = {
        "id": "p1", "name": "VEIO", "status": "active",
        "description": "x" * 200, "tags": ["ui", "assistant", "glass", "extra"],
        "attachments": [{"filename": "a"}], "links": [], "conversation_ids": ["c1"],
        "updated_at": "2026-12-16T00:00:00",
    }
    model = card_model(project, rtl=True, now=datetime(2026, 12, 16, 1, 0))
    assert model["name"] == "VEIO"
    assert len(model["description"]) <= 140
    assert model["tags"] == ["ui", "assistant", "glass"]
    assert model["facts"] == ["١ محادثة", "١ ملف", "٠ رابط"]


def test_project_validation_tags_and_responsive_grid():
    assert validate_name("  ") is not None
    assert validate_name("VEIO") is None
    assert parse_tags("ui, glass، ui") == ["ui", "glass"]
    assert grid_columns(280) == 1
    assert grid_columns(630) == 2
    assert grid_columns(2000) == 4


def test_native_widget_blur_is_a_safe_noop_off_windows(monkeypatch):
    monkeypatch.setattr(glass.sys, "platform", "linux")
    assert glass.apply_widget_blur(object()) == ""
    assert glass.clear_widget_blur(object()) is False


def test_qt_chat_and_projects_widgets_construct_when_pyside6_is_available(tmp_path, monkeypatch):
    import pytest
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from modules.core.features.veio_project_workspace import ProjectWorkspaceStore
    from modules.ui.chat_transcript import ChatTranscript
    from modules.ui.projects_workspace_page import ProjectsWorkspacePage
    from modules.ui.reveal import ReplyReveal

    app = QApplication.instance() or QApplication([])
    store = ProjectWorkspaceStore(tmp_path / "workspaces")
    project = store.create_project("مشروع اختبار", description="واجهة VEIO")
    page = ProjectsWorkspacePage(store, authorize=lambda _description: True)
    page.refresh()
    page.open_project(project["id"])
    assert page.detail_title.text() == "مشروع اختبار"
    assert page.f_name.text() == "مشروع اختبار"
    page.show_list()

    transcript = ChatTranscript()
    bubble = transcript.append_message(
        "<p>رد تجريبي من LUNA</p>", sender="LOKY", index=0,
        can_regen=True, timestamp="2026-12-16T14:07:00",
    )
    assert transcript.count_messages() == 1
    assert bubble.actions.isHidden()
    assert len(bubble._buttons) == 3
    transcript.show()
    bubble.setFocus()
    app.processEvents()
    assert not bubble.actions.isHidden()
    transcript.clear()
    assert transcript.count_messages() == 0

    monkeypatch.setenv("VEIO_REVEAL", "1")
    monkeypatch.setenv("VEIO_REDUCE_MOTION", "0")
    reveal = ReplyReveal(transcript, lambda partial, _final: f"<p>{partial}</p>")
    full_text = "This is a complete LUNA response that is long enough to test the progressive reveal path."
    assert reveal.start(full_text, sender="LOKY", index=0, can_regen=True)
    revealed_bubble = reveal._bubble
    reveal.finish()
    assert full_text in revealed_bubble.browser.toPlainText()
    assert reveal.running() is False
    page.close()
    transcript.close()
    app.processEvents()


def test_frost_qss_uses_existing_theme_roles_without_missing_tokens():
    from luna_design.qss import _frost_home_qss
    from luna_design.themes import build_theme
    from luna_design.tokens import FONT_SIZES, RADIUS

    css = _frost_home_qss(build_theme("frost_dark"), RADIUS, FONT_SIZES, "right")
    assert "assistantMessageBubble" in css
    assert "projectCard" in css
    assert "projectStatus[status=" in css


def test_reveal_respects_reduced_motion_and_explicit_disable(monkeypatch):
    from modules.ui.reveal import reveal_enabled

    monkeypatch.setenv("VEIO_REVEAL", "1")
    monkeypatch.setenv("VEIO_REDUCE_MOTION", "0")
    assert reveal_enabled() is True
    monkeypatch.setenv("VEIO_REDUCE_MOTION", "1")
    assert reveal_enabled() is False
    monkeypatch.setenv("VEIO_REDUCE_MOTION", "0")
    monkeypatch.setenv("VEIO_REVEAL", "0")
    assert reveal_enabled() is False
