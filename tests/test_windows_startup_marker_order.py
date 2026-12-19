"""Regression tests for the packaged Windows startup-health criterion."""
from __future__ import annotations

import ast
from pathlib import Path


MAIN_PATH = Path(__file__).resolve().parents[1] / "main.py"


def _top_level_calls(tree: ast.Module, function_name: str) -> list[ast.Call]:
    calls: list[ast.Call] = []
    for statement in tree.body:
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        for node in ast.walk(statement):
            if not isinstance(node, ast.Call):
                continue
            function = node.func
            name = function.id if isinstance(function, ast.Name) else (
                function.attr if isinstance(function, ast.Attribute) else None
            )
            if name == function_name:
                calls.append(node)
    return sorted(calls, key=lambda call: call.lineno)


def _main_tree() -> ast.Module:
    return ast.parse(MAIN_PATH.read_text(encoding="utf-8"))


def test_feature_center_services_are_bound_before_page_construction_and_rebound():
    tree = _main_tree()
    bind_lines = [call.lineno for call in _top_level_calls(
        tree, "_bind_feature_center_services"
    )]
    page_lines = [call.lineno for call in _top_level_calls(
        tree, "open_features_center"
    )]

    assert len(bind_lines) >= 2, "feature-center services must be pre-bound and rebound"
    assert len(page_lines) == 1, "expected one feature-center page construction"
    assert bind_lines[0] < page_lines[0] < bind_lines[-1], (
        "CAPABILITIES and callbacks must be available before open_features_center(), "
        "then rebound to the created page"
    )


def test_integrations_center_services_are_bound_before_page_construction_and_rebound():
    tree = _main_tree()
    bind_lines = [call.lineno for call in _top_level_calls(
        tree, "_bind_integrations_center_page_services"
    )]
    page_lines = [call.lineno for call in _top_level_calls(
        tree, "open_integrations_center"
    )]

    assert len(bind_lines) == 2, "integrations center must be pre-bound and rebound"
    assert len(page_lines) == 1, "expected one integrations-center page construction"
    assert bind_lines[0] < page_lines[0] < bind_lines[1], (
        "integrations helpers must be available before open_integrations_center(), "
        "then rebound to the created page"
    )


def test_semantic_memory_refresh_occurs_only_after_service_binding():
    tree = _main_tree()
    bind_lines = [call.lineno for call in _top_level_calls(
        tree, "_bind_semantic_memory_page_services"
    )]
    refresh_lines = [call.lineno for call in _top_level_calls(
        tree, "refresh_semantic_memory_page"
    )]

    assert len(bind_lines) == 1
    assert len(refresh_lines) == 1
    assert bind_lines[0] < refresh_lines[0], (
        "semantic-memory page refresh must follow UI service binding"
    )


def test_packaged_build_declares_runtime_agent_modules_as_hidden_imports():
    spec_path = Path(__file__).resolve().parents[1] / "VEIO.spec"
    spec = spec_path.read_text(encoding="utf-8")

    required_modules = (
        "modules.core.agents.luna_team_runtime",
        "modules.core.agents.luna_multi_provider_team",
        "modules.core.agents.computer_control_facade",
    )
    main = MAIN_PATH.read_text(encoding="utf-8")
    for module in required_modules:
        assert f'"{module}"' in spec, (
            f"PyInstaller must collect the canonical runtime module: {module}"
        )
        assert f"from {module} import " in main, (
            f"main.py must import the module using its packaged name: {module}"
        )


def test_packaged_smoke_requires_fresh_marker_and_post_marker_process_stability():
    smoke_path = Path(__file__).resolve().parents[1] / "packaging" / "windows" / "veio_smoke_test.ps1"
    smoke = smoke_path.read_text(encoding="utf-8")

    cleanup_call = smoke.index("    Clear-StaleStartupArtifacts\n")
    process_start = smoke.index("    $Process = Start-Process")
    marker_observed = smoke.index("$StartupMarkerObserved = $true")
    stability_confirmed = smoke.index(
        "Process remained alive for $PostMarkerStabilitySeconds seconds"
    )

    assert cleanup_call < process_start, (
        "stale startup logs must be deleted before VEIO.exe is launched"
    )
    assert "$PostMarkerStabilitySeconds = 3" in smoke
    assert marker_observed < stability_confirmed, (
        "the post-marker stability check must occur after a fresh marker is observed"
    )



def test_startup_complete_marker_is_the_last_initialization_before_qt_event_loop():
    tree = _main_tree()
    marker_indices: list[int] = []
    event_loop_indices: list[int] = []

    for index, statement in enumerate(tree.body):
        if not isinstance(statement, ast.Expr) or not isinstance(statement.value, ast.Call):
            continue
        call = statement.value
        function = call.func
        is_lok_audit = (
            isinstance(function, ast.Attribute)
            and function.attr == "audit"
            and isinstance(function.value, ast.Name)
            and function.value.id == "LOK"
        )
        if (
            is_lok_audit
            and call.args
            and isinstance(call.args[0], ast.Constant)
            and call.args[0].value == "application_startup_complete"
        ):
            marker_indices.append(index)

        is_qt_event_loop = (
            isinstance(function, ast.Attribute)
            and function.attr == "exit"
            and isinstance(function.value, ast.Name)
            and function.value.id == "sys"
            and len(call.args) == 1
            and isinstance(call.args[0], ast.Call)
            and isinstance(call.args[0].func, ast.Attribute)
            and call.args[0].func.attr == "exec"
            and isinstance(call.args[0].func.value, ast.Name)
            and call.args[0].func.value.id == "app"
        )
        if is_qt_event_loop:
            event_loop_indices.append(index)

    assert len(marker_indices) == 1, "expected exactly one startup-health marker"
    assert len(event_loop_indices) == 1, "expected exactly one Qt event-loop entry"
    assert marker_indices[0] == event_loop_indices[0] - 1, (
        "the startup marker must be the final top-level initialization statement "
        "immediately before app.exec(), so packaged smoke cannot pass early"
    )
