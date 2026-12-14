"""Guard the optional local LUNA VRM viewer build on Windows."""
from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_vrm_viewer_declares_the_documented_node_runtime():
    package = json.loads(
        (ROOT / "tools" / "luna-vrm-viewer" / "package.json").read_text(
            encoding="utf-8"
        )
    )
    assert package["engines"]["node"] == ">=22"


def test_windows_vrm_viewer_builder_checks_node_npm_and_build_output():
    script = (ROOT / "tools" / "build_luna_vrm_viewer.bat").read_text(
        encoding="utf-8"
    )

    assert 'pushd "%~dp0luna-vrm-viewer"' in script
    assert "popd" in script
    assert "cd /d" not in script
    assert "where node" in script
    assert "where npm" in script
    assert "Node.js 22+" in script
    assert "npm install --no-audit --no-fund" in script
    assert "npm run build" in script
    assert 'if not exist "%~dp0..\\assets\\luna_avatar\\viewer.bundle.js"' in script
    assert "%%~zF LEQ 0" in script
    assert "endlocal & exit /b 0" in script


def test_vrm_viewer_builder_stops_when_node_or_npm_is_missing():
    script = (ROOT / "tools" / "build_luna_vrm_viewer.bat").read_text(
        encoding="utf-8"
    )
    assert script.index("where node") < script.index("npm install")
    assert script.index("where npm") < script.index("npm install")
    assert script.index("Node.js 22+") < script.index("npm install")
    assert script.index("npm run build") < script.index("viewer.bundle.js")
