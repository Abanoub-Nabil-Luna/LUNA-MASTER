from __future__ import annotations

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
UI_PATH = ROOT / "modules" / "ui" / "veio_extensions_center.py"


def _call_name(node: ast.Call) -> str:
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return ""


def test_bundled_skill_navigation_resets_filters_before_refreshing():
    tree = ast.parse(UI_PATH.read_text(encoding="utf-8"))
    functions = [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    navigation = next(node for node in functions if node.name == "open_bundled_skill")
    calls = [_call_name(node) for node in ast.walk(navigation) if isinstance(node, ast.Call)]
    assert "_reset_installed_skill_filters" in calls
    assert calls.index("_reset_installed_skill_filters") < calls.index("refresh_skills")

    helper = next(node for node in functions if node.name == "_reset_installed_skill_filters")
    helper_calls = {_call_name(node) for node in ast.walk(helper) if isinstance(node, ast.Call)}
    assert {"clear", "setCurrentIndex", "setChecked"} <= helper_calls


def test_all_daily_life_and_wellness_skills_have_store_actions():
    tree = ast.parse(UI_PATH.read_text(encoding="utf-8"))
    required = {
        "ai-health-coach",
        "medical-health",
        "medication-intelligence",
        "nutrition-intelligence",
        "fitness-intelligence",
        "sleep-intelligence",
        "mental-wellness",
        "life-admin",
        "personal-finance",
        "subscription-audit",
        "smart-inbox-triage",
        "travel-planner",
        "meal-planner-grocery",
        "shopping-research",
    }
    found = {
        node.args[0].value
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and _call_name(node) == "open_bundled_skill"
        and node.args
        and isinstance(node.args[0], ast.Constant)
        and isinstance(node.args[0].value, str)
    }
    assert required <= found
