from __future__ import annotations

from pathlib import Path

from modules.services.agent_tools import _luna_browser_profiles_root


def test_windows_browser_profiles_use_local_appdata_not_install_directory(tmp_path):
    local_app_data = tmp_path / "AppData" / "Local"
    root = _luna_browser_profiles_root(
        platform="nt",
        environ={"LOCALAPPDATA": str(local_app_data)},
        home=tmp_path / "home",
    )

    assert root == local_app_data / "VEIO" / "browser_profiles"


def test_windows_browser_profiles_have_a_writable_home_fallback(tmp_path):
    home = tmp_path / "home"
    root = _luna_browser_profiles_root(
        platform="nt",
        environ={},
        home=home,
    )

    assert root == home / "AppData" / "Local" / "VEIO" / "browser_profiles"


def test_linux_browser_profiles_honor_xdg_data_home(tmp_path):
    data_home = tmp_path / "xdg-data"
    root = _luna_browser_profiles_root(
        platform="posix",
        environ={"XDG_DATA_HOME": str(data_home)},
        home=tmp_path / "home",
    )

    assert root == data_home / "VEIO" / "browser_profiles"
