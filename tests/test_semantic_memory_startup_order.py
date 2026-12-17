# -*- coding: utf-8 -*-
"""Regression coverage for semantic-memory page startup service ordering."""
from __future__ import annotations

import ast
from pathlib import Path

import modules.ui.semantic_memory_page as semantic_memory_page


UI_SERVICES = (
    "semantic_memory_delete_button",
    "semantic_memory_export_button",
    "semantic_memory_feedback",
    "semantic_memory_list",
    "semantic_memory_note",
    "semantic_memory_search",
)


def test_semantic_memory_refresh_is_safe_before_ui_services_are_bound(monkeypatch):
    for name in UI_SERVICES:
        monkeypatch.setattr(semantic_memory_page, name, None)

    # main connects the refresh callback before its service-binding block runs.
    assert semantic_memory_page.refresh_semantic_memory_page() is None


def test_main_first_semantic_memory_refresh_follows_service_binding():
    main_path = Path(__file__).resolve().parents[1] / "main.py"
    tree = ast.parse(main_path.read_text(encoding="utf-8"))

    def direct_call_line(function_name: str) -> int:
        lines = []
        for statement in tree.body:
            if not isinstance(statement, ast.Expr) or not isinstance(statement.value, ast.Call):
                continue
            func = statement.value.func
            if isinstance(func, ast.Name) and func.id == function_name:
                lines.append(statement.lineno)
        assert len(lines) == 1, f"expected exactly one top-level {function_name}() call"
        return lines[0]

    bind_line = direct_call_line("_bind_semantic_memory_page_services")
    refresh_line = direct_call_line("refresh_semantic_memory_page")
    assert refresh_line > bind_line, (
        "semantic-memory UI must be refreshed only after its services are bound"
    )
