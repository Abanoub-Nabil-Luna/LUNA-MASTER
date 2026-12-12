from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from loky_project_map import ProjectMapError, build_project_symbol_map  # noqa: E402


def _project(tmp_path: Path) -> Path:
    (tmp_path / "modules").mkdir()
    (tmp_path / "main.py").write_text(
        "from modules.service import shared_api\n"
        "def main():\n"
        "    return shared_api()\n",
        encoding="utf-8",
    )
    (tmp_path / "modules" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "modules" / "service.py").write_text(
        '"""Core service module."""\n'
        "class Service:\n"
        '    """Coordinates work."""\n'
        "    def run(self, task):\n"
        '        """Run a task."""\n'
        "        return task\n"
        "def shared_api():\n"
        '    """Public shared entry point."""\n'
        "    return Service().run('ok')\n",
        encoding="utf-8",
    )
    return tmp_path


def test_project_map_reports_symbols_imports_and_cross_file_references(tmp_path):
    root = _project(tmp_path)
    result = build_project_symbol_map(root)

    assert "Python files scanned: 3; parsed: 3" in result
    assert "main.py" in result
    assert "modules/service.py" in result
    assert "class Service" in result
    assert "shared_api" in result
    assert "referenced by 1 other file(s)" in result
    assert "from modules.service import shared_api" in result
    assert "Run a task." in result
    assert "no project code was imported or executed" in result


def test_project_map_never_executes_project_files(tmp_path):
    root = tmp_path
    marker = root / "executed.txt"
    (root / "danger.py").write_text(
        "from pathlib import Path\n"
        f"Path({str(marker)!r}).write_text('executed')\n"
        "def harmless():\n"
        "    return True\n",
        encoding="utf-8",
    )

    result = build_project_symbol_map(root)
    assert "harmless" in result
    assert not marker.exists()


def test_project_map_excludes_vendor_runtime_and_sensitive_files(tmp_path):
    root = _project(tmp_path)
    for folder in ("third_party", ".venv", "node_modules", "lok_data", ".loky_backups"):
        d = root / folder
        d.mkdir()
        (d / "secret_module.py").write_text("def secret(): pass\n", encoding="utf-8")
    (root / ".env").write_text("API_KEY=do-not-show\n", encoding="utf-8")

    result = build_project_symbol_map(root)
    assert "third_party" not in result
    assert "secret_module" not in result
    assert "do-not-show" not in result


@pytest.mark.parametrize("folder", ["../outside", "/tmp", r"C:\Windows", "third_party"])
def test_project_map_rejects_unsafe_or_excluded_folder(tmp_path, folder):
    with pytest.raises(ProjectMapError):
        build_project_symbol_map(tmp_path, folder)


def test_project_map_is_bounded_and_reports_clipped_scan(tmp_path):
    for i in range(18):
        (tmp_path / f"module_{i:02d}.py").write_text(
            f"def public_{i}():\n    return {i}\n",
            encoding="utf-8",
        )
    result = build_project_symbol_map(tmp_path, max_files=10, max_chars=2000)
    assert len(result) <= 2000
    assert "Scan capped at 10 Python files" in result or "Map clipped" in result


def test_project_map_skips_invalid_python_syntax(tmp_path):
    (tmp_path / "good.py").write_text("def good(): return 1\n", encoding="utf-8")
    (tmp_path / "broken.py").write_text("def broken(:\n", encoding="utf-8")
    result = build_project_symbol_map(tmp_path)
    assert "parsed: 1; skipped: 1" in result
    assert "good" in result
    assert "broken" not in result


def test_project_map_rejects_symlink_folder(tmp_path):
    outside = tmp_path.parent / (tmp_path.name + "-outside")
    outside.mkdir(exist_ok=True)
    (outside / "private.py").write_text("def secret(): pass\n", encoding="utf-8")
    link = tmp_path / "linked"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Symlink creation unavailable on this runner.")
    with pytest.raises(ProjectMapError, match="رمزية"):
        build_project_symbol_map(tmp_path, "linked")


def test_project_map_limits_per_file_size(tmp_path):
    (tmp_path / "large.py").write_text("#" + ("x" * 600_000), encoding="utf-8")
    (tmp_path / "small.py").write_text("def small(): return True\n", encoding="utf-8")
    result = build_project_symbol_map(tmp_path)
    assert "small" in result
    assert "large" not in result


def test_main_registers_project_symbol_map_as_read_only_project_tool():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    # أدوات الوكيل مستخرجة إلى modules/services/agent_tools.py (المرحلة الثالثة)؛
    # مصدرها الحرفي يُلحق هنا حتى تبقى اختبارات العقد على نفس النص.
    source += '\n' + (ROOT / 'modules' / 'services' / 'agent_tools.py').read_text(encoding='utf-8')
    assert "def project_symbol_map_tool(args):" in source
    assert "build_project_symbol_map(" in source
    assert "Tool('project_symbol_map'" in source
    assert "never imports or executes project code" in source
