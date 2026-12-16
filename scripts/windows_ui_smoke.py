"""Visible, real-Qt Windows smoke test for VEIO Projects, chat and native glass.

Run from the repository root:
    py -3.11 scripts/windows_ui_smoke.py --output artifacts/windows-ui-smoke --pause

Uses production ProjectsWorkspacePage, ChatTranscript, ReplyReveal, line icons,
Frost QSS and the native Windows glass helper. All project data is isolated in
a temporary folder; the user's real VEIO workspaces are never opened or changed.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from PySide6.QtCore import QPoint, Qt, qVersion
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication, QDialog, QFrame, QHBoxLayout, QLabel, QMessageBox, QPushButton,
    QVBoxLayout, QWidget,
)

from luna_design import glass
from luna_design.qss import window_qss
from modules.core.features.veio_project_workspace import ProjectWorkspaceStore
from modules.ui.chat_transcript import ChatTranscript
from modules.ui.line_icons import icon_names, line_icon
from modules.ui.projects_workspace_page import ProjectsWorkspacePage
from modules.ui.reveal import ReplyReveal


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def save_window(window: QWidget, screen, output: Path, name: str) -> str:
    """Capture a required visual artifact or fail the smoke test explicitly."""
    QApplication.processEvents()
    QTest.qWait(120)
    pixmap = None
    if screen is not None:
        try:
            pixmap = screen.grabWindow(int(window.winId()))
        except Exception:
            # Some Windows display drivers reject native window capture while
            # QWidget.grab() can still provide a usable client-area screenshot.
            pixmap = None
    if pixmap is None or pixmap.isNull():
        pixmap = window.grab()
    if pixmap.isNull():
        raise RuntimeError(
            f"Qt could not capture a non-empty screenshot for required artifact: {name}"
        )
    target = output / name
    if not pixmap.save(str(target), "PNG") or not target.is_file() or target.stat().st_size <= 0:
        raise RuntimeError(f"Qt could not save required screenshot artifact: {name}")
    return str(target)


def find_button(parent: QWidget, text: str) -> QPushButton:
    for button in parent.findChildren(QPushButton):
        if button.text().strip() == text:
            return button
    raise AssertionError(f"Could not find visible button: {text}")


def run_projects_smoke(page: ProjectsWorkspacePage, store: ProjectWorkspaceStore,
                       fixture_file: Path, screenshots: list, window: QWidget,
                       screen, output: Path) -> dict:
    result = {"status": "failed", "checks": {}}
    # Exercise the actual New Project button and dialog path, not only the store API.
    with patch("modules.ui.projects_workspace_page._NewProjectDialog") as dialog_type:
        dialog = dialog_type.return_value
        dialog.exec.return_value = QDialog.DialogCode.Accepted
        dialog.values.return_value = {
            "name": "VEIO Windows UI Smoke",
            "description": "Temporary visual regression fixture. Safe to delete.",
            "tags": ["windows", "ui", "smoke"],
        }
        page.new_button.click()

    project_id = page._current_id
    project = store.get_project(project_id)
    result["checks"]["create_project_through_ui"] = (
        bool(project_id)
        and project["name"] == "VEIO Windows UI Smoke"
        and project["tags"] == ["windows", "ui", "smoke"]
        and page.stack.currentIndex() == 1
    )
    assert result["checks"]["create_project_through_ui"], "New Project UI did not create/open the fixture."
    result["checks"]["open_project_detail"] = (
        page.stack.currentIndex() == 1 and page.f_name.text() == "VEIO Windows UI Smoke"
    )
    assert result["checks"]["open_project_detail"], "Projects detail did not open."

    page.f_name.setText("VEIO UI Smoke — edited")
    page.f_description.setPlainText("Project detail editor was exercised on Windows.")
    page.f_instructions.setPlainText("Keep this test fixture local; do not execute these instructions.")
    page.f_tags.setText("windows, smoke, frost")
    page.f_status.setCurrentIndex(page.f_status.findData("paused"))
    page.save_button.click()
    saved = store.get_project(project_id)
    result["checks"]["save_project_metadata"] = (
        saved["name"] == "VEIO UI Smoke — edited"
        and saved["status"] == "paused"
        and saved["instructions"].startswith("Keep this test fixture")
        and saved["tags"] == ["windows", "smoke", "frost"]
    )
    assert result["checks"]["save_project_metadata"], "Project edits did not persist."

    page.f_link.setText("https://example.com/veio-ui-smoke")
    find_button(page, "إضافة رابط").click()
    saved = store.get_project(project_id)
    result["checks"]["add_project_link"] = (
        len(saved.get("links", [])) == 1
        and saved["links"][0]["url"] == "https://example.com/veio-ui-smoke"
    )
    assert result["checks"]["add_project_link"], "Project link was not persisted."

    with patch(
        "modules.ui.projects_workspace_page.QFileDialog.getOpenFileNames",
        return_value=([str(fixture_file)], "All files (*)"),
    ):
        find_button(page, "إضافة ملفات").click()
    saved = store.get_project(project_id)
    result["checks"]["add_project_attachment"] = (
        len(saved.get("attachments", [])) == 1
        and saved["attachments"][0]["filename"] == fixture_file.name
    )
    assert result["checks"]["add_project_attachment"], "Project attachment was not added."

    page.f_files.setCurrentRow(0)
    find_button(page, "إزالة المحدد").click()
    saved = store.get_project(project_id)
    result["checks"]["remove_project_attachment"] = not saved.get("attachments")
    assert result["checks"]["remove_project_attachment"], "Project attachment was not removed."

    detail_path = save_window(window, screen, output, "02-project-detail.png")
    if detail_path:
        screenshots.append(detail_path)

    page.show_list()
    page.search.clear()
    page._set_filter("paused")
    result["checks"]["status_filter"] = page.grid.count() == 1
    assert result["checks"]["status_filter"], "Paused filter did not return the edited project."

    card = page.grid.itemAt(0).widget() if page.grid.count() else None
    if card is not None:
        QTest.mouseClick(card, Qt.MouseButton.LeftButton)
        QTest.qWait(80)
    result["checks"]["open_project_card_by_mouse"] = page.stack.currentIndex() == 1
    assert result["checks"]["open_project_card_by_mouse"], "Project card click did not open detail."

    page.show_list()
    page.search.setText("this-project-does-not-exist")
    QApplication.processEvents()
    result["checks"]["empty_search_state"] = page.empty.isVisible()
    assert result["checks"]["empty_search_state"], "Empty search state is not visible."

    page.search.clear()
    page._set_filter("all")
    list_path = save_window(window, screen, output, "01-projects-list.png")
    if list_path:
        screenshots.append(list_path)

    # Destructive cleanup is confined to the isolated temporary workspace.
    page.open_project(project_id)
    with patch(
        "modules.ui.projects_workspace_page.QMessageBox.question",
        return_value=QMessageBox.StandardButton.Yes,
    ):
        page.delete_button.click()
    remaining_ids = {
        row["id"] for row in store.list_projects(include_archived=True)
    }
    deleted = project_id not in remaining_ids
    result["checks"]["delete_project_through_ui"] = (
        deleted and page.stack.currentIndex() == 0 and page.empty.isVisible()
    )
    assert result["checks"]["delete_project_through_ui"], "Delete Project UI did not remove the fixture."
    deleted_path = save_window(window, screen, output, "07-projects-after-delete.png")
    if deleted_path:
        screenshots.append(deleted_path)

    result["status"] = "passed"
    result["project_id"] = project_id
    return result


def run_chat_smoke(transcript: ChatTranscript, screenshots: list,
                   window: QWidget, screen, output: Path) -> dict:
    result = {"status": "failed", "checks": {}}
    transcript.clear()
    transcript.append_message(
        "<p>رسالة المستخدم في اختبار Windows.</p>",
        sender="أنت", index=0,
    )
    bubble = transcript.append_message(
        "<h3>رد LUNA التجريبي</h3><p>رسالة طويلة لاختبار التفاف النص وأزرار النسخ والاستماع وإعادة التوليد.</p>",
        sender="LOKY", index=1, can_regen=True,
        timestamp="2026-12-16T14:07:00",
    )
    window.show()
    QApplication.processEvents()
    result["checks"]["rounded_message_created"] = (
        bubble.objectName() == "assistantMessageBubble"
        and transcript.count_messages() == 2
        and bubble.time_label.isVisible()
        and len(bubble._buttons) == 3
    )
    assert result["checks"]["rounded_message_created"], "Rounded LUNA message did not initialize."

    emitted: list[str] = []
    transcript.anchorClicked.connect(lambda url: emitted.append(url.toString()))

    QTest.mouseMove(bubble, QPoint(max(4, bubble.width() // 2), max(4, bubble.height() // 2)))
    QTest.qWait(160)
    QApplication.processEvents()
    result["checks"]["hover_reveals_actions"] = bubble.actions.isVisible()
    assert result["checks"]["hover_reveals_actions"], "Hover did not reveal message actions."
    hover_path = save_window(window, screen, output, "03-chat-hover-actions.png")
    if hover_path:
        screenshots.append(hover_path)

    for index, expected in enumerate(("act://copy/1", "act://speak/1", "act://regen/1")):
        bubble._buttons[index].click()
        QApplication.processEvents()
        result["checks"][f"action_{index + 1}_emits_handler_url"] = bool(
            emitted and emitted[-1] == expected
        )
        assert result["checks"][f"action_{index + 1}_emits_handler_url"], (
            f"Message action emitted {emitted[-1] if emitted else 'nothing'}, expected {expected}."
        )

    QTest.mouseMove(window, QPoint(10, 10))
    bubble.setFocus(Qt.FocusReason.OtherFocusReason)
    QApplication.processEvents()
    result["checks"]["keyboard_focus_reveals_actions"] = bubble.actions.isVisible()
    assert result["checks"]["keyboard_focus_reveals_actions"], "Keyboard focus did not reveal message actions."
    focus_path = save_window(window, screen, output, "04-chat-keyboard-actions.png")
    if focus_path:
        screenshots.append(focus_path)

    transcript.clear()
    reveal = ReplyReveal(transcript, lambda partial, _final: f"<p>{partial}</p>")
    complete_reply = (
        "This is a complete LUNA answer used to verify progressive rendering. "
        "The complete response must remain available after the timer finishes."
    )
    result["checks"]["reveal_started"] = reveal.start(
        complete_reply, sender="LOKY", index=0, can_regen=True,
        timestamp="2026-12-16T14:08:00",
    )
    assert result["checks"]["reveal_started"], "Progressive reply reveal did not start."
    shown_bubble = reveal._bubble
    QTest.qWait(2200)
    QApplication.processEvents()
    result["checks"]["reveal_finishes_with_complete_text"] = (
        not reveal.running() and shown_bubble is not None
        and complete_reply in shown_bubble.browser.toPlainText()
    )
    assert result["checks"]["reveal_finishes_with_complete_text"], "Progressive reveal lost or truncated text."
    reveal_path = save_window(window, screen, output, "05-chat-progressive-reveal.png")
    if reveal_path:
        screenshots.append(reveal_path)

    result["status"] = "passed"
    return result


def run_glass_smoke(rail_panel: QFrame, screenshots: list,
                    window: QWidget, screen, output: Path) -> dict:
    build = glass.windows_build()
    expected = glass.resolve_backdrop(build)
    configured = str(os.environ.get("VEIO_GLASS", os.environ.get("LUNA_GLASS", "")) or "").strip().lower()
    result = {
        "windows_build": build,
        "expected_mode": expected,
        "configured_override": configured or None,
        "status": "not_attempted",
    }

    mode = glass.apply_widget_blur(
        rail_panel, dark=True, bg_hex="#0D1A24", alpha=146
    )
    result["actual_mode"] = mode or "fallback"
    result["native_blur_applied"] = bool(mode)
    result["checks"] = {
        "disabled_override_resolves_off": glass.resolve_backdrop(build, "off") == "off",
        "simulate_override_resolves_simulate": glass.resolve_backdrop(build, "simulate") == "simulate",
        "density_is_bounded": 0 <= glass.tint_argb("#0D1A24", 146) <= 0xFFFFFFFF,
    }

    if expected in ("off", "simulate") or configured in ("off", "0", "false", "no", "simulate", "sim"):
        result["status"] = "skipped_by_configuration"
    elif mode:
        result["status"] = "applied"
    else:
        result["status"] = "fallback"
        result["fallback_reason"] = (
            "Windows did not accept the native AccentPolicy call; normal Frost/QSS remains active."
        )

    blur_path = save_window(window, screen, output, "06-windows-rail-blur.png")
    if blur_path:
        screenshots.append(blur_path)

    if mode:
        result["clear_succeeded"] = bool(glass.clear_widget_blur(rail_panel))
        result["checks"]["clear_native_blur"] = result["clear_succeeded"]
        if not result["clear_succeeded"]:
            raise AssertionError("Native Windows blur could not be cleared from the test widget.")
        result["reapply_mode"] = glass.apply_widget_blur(
            rail_panel, dark=True, bg_hex="#0D1A24", alpha=146
        ) or ""
        result["checks"]["reapply_native_blur"] = bool(result["reapply_mode"])
        if not result["checks"]["reapply_native_blur"]:
            raise AssertionError("Native Windows blur could not be reapplied after clearing.")
    else:
        result["checks"]["safe_fallback"] = True
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="VEIO native Windows UI smoke test")
    parser.add_argument("--output", default="artifacts/windows-ui-smoke")
    parser.add_argument("--pause", action="store_true", help="Keep the visual test window open until Enter is pressed.")
    parser.add_argument("--require-blur", action="store_true", help="Fail if the native Windows blur call is rejected.")
    args = parser.parse_args()

    output = Path(args.output)
    if not output.is_absolute():
        output = REPO_ROOT / output
    output.mkdir(parents=True, exist_ok=True)

    report = {
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "platform": platform.platform(),
        "python": sys.version,
        "qt_version": qVersion(),
        "screenshots": [],
        "checks": {},
        "status": "failed",
    }
    errors: list[str] = []
    temp = tempfile.TemporaryDirectory(prefix="veio-windows-ui-smoke-")
    app = QApplication.instance() or QApplication(["VEIO Windows UI Smoke"])
    app.setApplicationName("VEIO Windows UI Smoke")
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

    window = QWidget()
    window.setObjectName("veioWindowsUiSmoke")
    window.setWindowTitle("VEIO — Windows UI / Projects / Chat / Frost Blur Smoke Test")
    window.resize(1280, 720)
    window.setMinimumSize(1080, 620)
    window.setStyleSheet(window_qss("frost_dark", "ice"))

    root = QVBoxLayout(window)
    root.setContentsMargins(14, 12, 14, 12)
    root.setSpacing(10)
    header = QLabel("VEIO  /  اختبار الواجهة الفعلي على Windows")
    header.setObjectName("pageTitle")
    root.addWidget(header)

    body = QHBoxLayout()
    body.setSpacing(12)
    root.addLayout(body, 1)

    glass_stage = QFrame()
    glass_stage.setObjectName("glassPreviewStage")
    glass_stage.setFixedWidth(164)
    glass_stage.setStyleSheet(
        "QFrame#glassPreviewStage {"
        "background: qlineargradient(x1:0,y1:0,x2:1,y2:1,"
        "stop:0 #152D48,stop:0.35 #624E93,stop:0.68 #167E91,stop:1 #25364A);"
        "border: 1px solid #526E8C; border-radius: 18px; }"
    )
    stage_title = QLabel("FROST RAIL")
    stage_title.setStyleSheet("color: white; background: transparent; font-weight: 700;")
    stage_title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
    stage_layout = QVBoxLayout(glass_stage)
    stage_layout.setContentsMargins(8, 12, 8, 12)
    stage_layout.addWidget(stage_title)
    stage_layout.addStretch(1)
    rail_panel = QFrame(glass_stage)
    rail_panel.setObjectName("railBlurPreview")
    rail_panel.setStyleSheet(
        "QFrame#railBlurPreview { background-color: rgba(8, 20, 33, 146);"
        "border: 1px solid rgba(210,235,255,130); border-radius: 14px; }"
    )
    rail_layout = QVBoxLayout(rail_panel)
    rail_layout.setContentsMargins(10, 12, 10, 12)
    for label in ("◉  VEIO", "⌂  Home", "▤  Projects", "✧  LUNA", "⚙  Settings"):
        item = QLabel(label)
        item.setStyleSheet("color: #F1F8FF; background: transparent;")
        rail_layout.addWidget(item)
    rail_panel.setFixedHeight(210)
    stage_layout.addWidget(rail_panel)
    stage_layout.addStretch(1)
    body.addWidget(glass_stage)

    notes: list[str] = []
    store = ProjectWorkspaceStore(Path(temp.name) / "project-store")
    page = ProjectsWorkspacePage(
        store,
        authorize=lambda _description: True,
        rtl=lambda: True,
        icon_color=lambda: "#48D8F2",
        notify=notes.append,
        parent=window,
    )
    page.setMinimumWidth(420)
    body.addWidget(page, 5)

    transcript = ChatTranscript(window)
    transcript.setMinimumWidth(390)
    body.addWidget(transcript, 5)

    screen = app.primaryScreen()
    if screen is None:
        errors.append("Qt did not expose a primary display screen.")
    else:
        geometry = screen.availableGeometry()
        report["screen"] = {
            "name": screen.name(),
            "available_geometry": {"width": geometry.width(), "height": geometry.height()},
            "device_pixel_ratio": screen.devicePixelRatio(),
        }
        window.resize(min(1280, max(1080, geometry.width() - 24)),
                      min(720, max(620, geometry.height() - 48)))

    window.show()
    window.raise_()
    window.activateWindow()
    QTest.qWait(400)
    QApplication.processEvents()

    fixture_file = Path(temp.name) / "smoke-attachment.txt"
    fixture_file.write_text("VEIO Windows UI smoke attachment. Local test fixture only.\\n", encoding="utf-8")

    try:
        result = run_projects_smoke(page, store, fixture_file, report["screenshots"],
                                    window, screen, output)
        report["projects"] = result
        report["checks"]["projects"] = result["status"] == "passed"
    except Exception as error:
        errors.append(f"Projects: {type(error).__name__}: {error}")
        report["projects"] = {"status": "failed", "error": str(error)}

    try:
        result = run_chat_smoke(transcript, report["screenshots"], window, screen, output)
        report["chat"] = result
        report["checks"]["chat"] = result["status"] == "passed"
    except Exception as error:
        errors.append(f"Chat: {type(error).__name__}: {error}")
        report["chat"] = {"status": "failed", "error": str(error)}

    try:
        names = icon_names()
        icons = [line_icon(name, "#48D8F2", 20) for name in names]

        def has_visible_pixels(icon) -> bool:
            if icon is None:
                return False
            pixmap = icon.pixmap(40, 40)
            if pixmap.isNull():
                return False
            image = pixmap.toImage()
            return any(
                image.pixelColor(x, y).alpha() > 0
                for y in range(image.height())
                for x in range(image.width())
            )

        report["checks"]["line_icons_render"] = bool(names) and all(
            has_visible_pixels(icon) for icon in icons
        )
        if not report["checks"]["line_icons_render"]:
            raise AssertionError("A line icon failed to produce a QIcon.")
    except Exception as error:
        errors.append(f"Line icons: {type(error).__name__}: {error}")

    try:
        report["glass"] = run_glass_smoke(
            rail_panel, report["screenshots"], window, screen, output
        )
        report["checks"]["glass_fallback_safe"] = bool(
            report["glass"]["native_blur_applied"]
            or report["glass"]["status"] in ("fallback", "skipped_by_configuration")
        )
        if args.require_blur and not report["glass"].get("native_blur_applied", False):
            errors.append(
                "Native Windows blur was required but not applied "
                f"(status={report['glass'].get('status', 'unknown')}, "
                f"mode={report['glass'].get('actual_mode', 'none')})."
            )
    except Exception as error:
        errors.append(f"Glass: {type(error).__name__}: {error}")
        report["glass"] = {"status": "failed", "error": str(error)}

    try:
        full_path = save_window(window, screen, output, "00-full-ui-preview.png")
        report["screenshots"].append(full_path)
    except Exception as error:
        errors.append(f"Full UI screenshot: {type(error).__name__}: {error}")

    report["errors"] = errors
    report["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    required = ("projects", "chat", "line_icons_render", "glass_fallback_safe")
    core_checks = all(report["checks"].get(key, False) for key in required)
    report["status"] = "passed" if core_checks and not errors else "failed"
    write_json(output / "windows-ui-smoke-report.json", report)

    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\\nScreenshots and JSON report: {output}")

    if args.pause:
        try:
            input("\\nThe VEIO smoke-test window is still open. Press Enter to close it...")
        except EOFError:
            pass
    window.close()
    QApplication.processEvents()
    temp.cleanup()
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
