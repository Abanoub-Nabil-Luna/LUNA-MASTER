# -*- coding: utf-8 -*-
"""Regression guard: main.py must always be a syntactically valid, single-copy
application entry point.

Background: commit 834e899f corrupted main.py with a duplicated/garbled tail
(~4,700 lines). The full test suite (1,200+ tests) stayed green because no test
ever compiled the entry point, so the app could not start at all while CI
passed. This module closes that gap: any future edit that breaks main.py
syntax, duplicates the file tail, or multiplies the startup markers fails here
first.
"""
from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
MAIN_PY = REPO_ROOT / "main.py"


@pytest.fixture(scope="module")
def main_source() -> str:
    assert MAIN_PY.exists(), "main.py must exist at the repository root"
    return MAIN_PY.read_text(encoding="utf-8")


def test_main_py_compiles(main_source: str) -> None:
    """The entry point must be valid Python — the app cannot start otherwise."""
    compile(main_source, "main.py", "exec")


def test_main_py_has_exactly_one_event_loop_exit(main_source: str) -> None:
    """Exactly one real application exit; duplicated tails are forbidden."""
    assert main_source.count("sys.exit(app.exec())") == 1


def test_main_py_has_exactly_one_startup_completion_marker(main_source: str) -> None:
    assert main_source.count("application_startup_complete") == 1


def test_main_py_has_no_duplicated_command_handlers(main_source: str) -> None:
    """Each command-matching handler block must appear once, not be re-pasted."""
    for marker in (
        "start_voice_match = re.match",
        "stop_voice_match = re.match",
        "tool_agent_match = (re.match",
    ):
        assert main_source.count(marker) == 1, f"duplicated handler: {marker}"


def test_main_py_ends_cleanly(main_source: str) -> None:
    """The file must end with the startup call, not mid-statement debris."""
    tail = main_source.rstrip().splitlines()[-1]
    assert tail.strip() == "sys.exit(app.exec())"
