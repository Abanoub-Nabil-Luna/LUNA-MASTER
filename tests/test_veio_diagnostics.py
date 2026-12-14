"""Tests for the Windows-facing VEIO diagnostics."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "diagnostics"))

import diagnose_veio as diagnostics  # noqa: E402
import install_requirements as installer  # noqa: E402


def _prepare_minimal_diagnostic(monkeypatch, tmp_path, modules):
    monkeypatch.setattr(diagnostics, "ROOT", tmp_path)
    monkeypatch.setattr(diagnostics, "FILES", [])
    monkeypatch.setattr(diagnostics, "MODULES", modules)
    monkeypatch.setattr(diagnostics, "TOOLS", {})
    monkeypatch.setattr(diagnostics.importlib.util, "find_spec", lambda _name: None)
    monkeypatch.setattr(diagnostics.os, "getenv", lambda _key, default="": default)


def test_diagnostic_core_packages_stay_aligned_with_installer():
    assert diagnostics.CORE_DISTRIBUTIONS == installer.CORE


def test_missing_optional_package_is_nonfatal_and_has_exact_install_command(
    monkeypatch, tmp_path, capsys
):
    _prepare_minimal_diagnostic(
        monkeypatch, tmp_path, {"faster-whisper": "faster_whisper"}
    )

    assert diagnostics.main() == 0
    output = capsys.readouterr().out
    assert "MISSING (اختيارية) faster-whisper" in output
    assert (
        "python tools\\install_requirements.py --optional-package faster-whisper"
        in output
    )
    assert "مكتبات أساسية ناقصة: 0" in output


def test_missing_core_package_fails_and_points_to_core_installer(
    monkeypatch, tmp_path, capsys
):
    _prepare_minimal_diagnostic(monkeypatch, tmp_path, {"PySide6": "PySide6"})

    assert diagnostics.main() == 1
    output = capsys.readouterr().out
    assert "MISSING (أساسية) PySide6" in output
    assert "python tools\\install_requirements.py" in output


def test_diagnostic_batch_uses_venv_python_and_propagates_exit_code():
    script = (ROOT / "diagnose_veio.bat").read_text(encoding="utf-8")
    assert '".venv\\Scripts\\python.exe"' in script
    assert "if not exist \".venv\\Scripts\\python.exe\"" in script
    assert "exit /b %diagnose_exit%" in script


def test_transitive_import_time_dependencies_are_installer_core():
    """Keep the lightweight install aligned with dependencies loaded before UI startup."""
    startup_imports = {
        "main.py": {
            "psutil": "psutil",
            "sounddevice": "sounddevice",
            "python-dotenv": "from dotenv import load_dotenv",
            "groq": "from groq import Groq",
            "pyside6": "from PySide6.QtWidgets import",
        },
        "modules/core/core_voice/lok_wake_word.py": {
            "numpy": "import numpy as np",
        },
        "modules/learning/autonomous_learning.py": {
            "groq": "from groq import Groq",
            "pyside6": "from PySide6.QtCore import",
        },
        "modules/learning/self_improvement.py": {
            "python-dotenv": "from dotenv import load_dotenv",
            "groq": "from groq import Groq",
            "pyside6": "from PySide6.QtCore import",
        },
        "modules/core/core_foundation/lok_core.py": {
            "psutil": "import psutil",
        },
        "modules/core/features/loky_group1.py": {
            "psutil": "import psutil",
        },
    }

    for relative_path, dependencies in startup_imports.items():
        source = (ROOT / relative_path).read_text(encoding="utf-8")
        for distribution, import_statement in dependencies.items():
            assert import_statement in source, (
                f"{relative_path} no longer shows expected import {import_statement!r}; "
                "review the startup dependency contract."
            )
            assert distribution in installer.CORE, (
                f"{distribution} is imported by the startup path but is not a core dependency."
            )

    _, _, optional_requirements = installer.build_install_plan()
    optional_names = {
        installer.package_name(requirement) for requirement in optional_requirements
    }
    assert "faster-whisper" in optional_names
    assert "faster-whisper" not in installer.CORE


def test_optional_avatar_and_study_engines_are_reported_but_not_core():
    assert diagnostics.MODULES["PySide6-WebEngine"] == "PySide6.QtWebEngineCore"
    assert diagnostics.DISTRIBUTIONS["PySide6-WebEngine"] == "pyside6-webengine"
    assert diagnostics.MODULES["fsrs"] == "fsrs"
    assert diagnostics.DISTRIBUTIONS["fsrs"] == "fsrs"

    assert "pyside6-webengine" not in installer.CORE
    assert "fsrs" not in installer.CORE

    _, _, optional_requirements = installer.build_install_plan()
    optional_names = {
        installer.package_name(requirement) for requirement in optional_requirements
    }
    assert {"pyside6-webengine", "fsrs"} <= optional_names


def test_optional_dependency_catalog_is_fully_represented_in_diagnostics():
    _, _, optional_requirements = installer.build_install_plan()
    optional_names = {
        installer.package_name(requirement) for requirement in optional_requirements
    }
    diagnosed_names = set(diagnostics.DISTRIBUTIONS.values())
    assert optional_names <= diagnosed_names, (
        "Optional requirements missing from diagnostics: "
        + ", ".join(sorted(optional_names - diagnosed_names))
    )

    for label in diagnostics.MODULES:
        assert label in diagnostics.DISTRIBUTIONS, (
            f"Diagnostic module {label!r} has no pip distribution mapping."
        )
