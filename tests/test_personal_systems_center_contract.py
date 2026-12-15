# -*- coding: utf-8 -*-
"""Static integration contracts for the personal systems Qt center."""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UI_PATH = ROOT / "modules" / "ui" / "personal_systems_center.py"
MAIN_PATH = ROOT / "main.py"


def _function(tree: ast.AST, name: str, *, owner: str | None = None) -> ast.FunctionDef:
    if owner:
        classes = [node for node in ast.walk(tree) if isinstance(node, ast.ClassDef) and node.name == owner]
        assert len(classes) == 1, f"Expected one class named {owner}"
        scope = classes[0].body
    else:
        scope = getattr(tree, "body", [])
    functions = [node for node in scope if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name]
    assert len(functions) == 1, f"Expected one function named {name}"
    return functions[0]


def _calls(function: ast.FunctionDef) -> set[str]:
    return {
        node.func.attr if isinstance(node.func, ast.Attribute)
        else node.func.id if isinstance(node.func, ast.Name)
        else ""
        for node in ast.walk(function)
        if isinstance(node, ast.Call)
    }


def test_personal_systems_center_is_valid_python_and_exposes_all_six_domains():
    source = UI_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(UI_PATH))
    compile(tree, str(UI_PATH), "exec")

    center = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "PersonalSystemsCenter")
    tab_builder_calls = {
        node.args[0].value
        for node in ast.walk(center)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "_tab"
        and node.args
        and isinstance(node.args[0], ast.Constant)
    }
    assert {
        "حياة OS", "المدرب الشخصي", "محاكي القرارات",
        "الخزنة المالية", "مختبر الأفكار", "إدارة الوقت",
    } <= tab_builder_calls


def test_finance_vault_is_session_consented_and_revoked_on_close():
    source = UI_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(UI_PATH))
    unlock = _function(tree, "_unlock_finance", owner="PersonalSystemsCenter")
    close_event = _function(tree, "closeEvent", owner="PersonalSystemsCenter")
    opener = _function(tree, "open_personal_systems_center")

    assert "warning" in _calls(unlock)
    assert "grant_consent" in _calls(unlock)
    assert "revoke_consent" in _calls(_function(tree, "_lock_finance", owner="PersonalSystemsCenter"))
    assert "_lock_finance" in _calls(close_event)
    assert any(isinstance(node, ast.Try) and node.finalbody for node in ast.walk(opener))


def test_main_navigation_wires_existing_services_into_the_center():
    source = MAIN_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(MAIN_PATH))
    opener = _function(tree, "_open_personal_systems_workspace")
    calls = _calls(opener)
    assert "open_personal_systems_center" in calls
    text = source
    assert "nav_more_menu.addAction('الأنظمة الشخصية', _open_personal_systems_workspace)" in text
    for service in ("LIFE_OS", "PERSONAL_COACH", "SCENARIO_LAB", "FINANCE_VAULT", "IDEA_LAB", "TIME_LEDGER"):
        assert f"{service}=" in text
