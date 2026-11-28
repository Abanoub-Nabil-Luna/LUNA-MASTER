"""Tests for safe installed-app discovery and launch command routing."""
from pathlib import Path
from unittest.mock import patch

import computer_control as cc


def setup_function():
    cc.APPS.clear()
    cc.APP_DISPLAY_NAMES.clear()


def test_register_and_find_app_by_normalized_arabic_name():
    cc._register_app("الإعدادات", "ms-settings:")
    assert cc.find_app("الاعدادات") == "ms-settings:"


def test_scan_apps_discovers_start_menu_shortcuts(tmp_path, monkeypatch):
    menu = tmp_path / "Programs"
    menu.mkdir()
    (menu / "Visual Studio Code.lnk").write_text("shortcut", encoding="utf-8")
    monkeypatch.setattr(cc, "_start_menu_roots", lambda: [menu])
    monkeypatch.setattr(cc, "_read_start_apps", lambda: 0)
    monkeypatch.setattr(cc, "_read_app_paths", lambda: 0)
    monkeypatch.setattr(cc, "_read_uninstall_entries", lambda: 0)
    found = cc.scan_apps()
    assert "visual studio code" in found
    assert found["visual studio code"].endswith("Visual Studio Code.lnk")


def test_start_apps_entries_are_indexed(monkeypatch):
    monkeypatch.setattr(cc, "_read_start_apps", lambda: cc._register_app("Paint 3D", r"shell:AppsFolder\\Microsoft.Paint_8wekyb3d8bbwe!App") or 1)
    monkeypatch.setattr(cc, "_read_app_paths", lambda: 0)
    monkeypatch.setattr(cc, "_read_uninstall_entries", lambda: 0)
    monkeypatch.setattr(cc, "_start_menu_roots", lambda: [])
    found = cc.scan_apps()
    assert "paint 3d" in found
    assert found["paint 3d"].startswith("shell:AppsFolder")


def test_list_installed_apps_returns_human_names():
    cc._register_app("Visual Studio Code", "code.exe")
    cc._register_app("المفكرة", "notepad.exe")
    names = cc.list_installed_apps()
    assert "Visual Studio Code" in names
    assert "المفكرة" in names


def test_open_command_uses_os_startfile_without_shell(monkeypatch):
    cc._register_app("Demo App", r"C:\\Apps\\demo.exe")
    calls = []
    monkeypatch.setattr(cc.os, "name", "nt")
    monkeypatch.setattr(cc.os, "startfile", lambda target: calls.append(target), raising=False)
    answer = cc.execute_command("افتح Demo App")
    assert "تم إرسال طلب فتح" in answer
    assert calls == [r"C:\\Apps\\demo.exe"]


def test_list_command_is_supported():
    cc._register_app("Demo App", "demo.exe")
    answer = cc.execute_command("اعرض التطبيقات المثبتة")
    assert "Demo App" in answer


def test_unknown_app_does_not_execute_shell_text():
    answer = cc.execute_command("افتح demo.exe & whoami")
    assert "مش لاقي تطبيق" in answer
