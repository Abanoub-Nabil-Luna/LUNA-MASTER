#!/usr/bin/env python3
"""Static inventory of interactive Qt controls in VEIO's desktop UI.

This is a conservative review aid, not a proof that a control is functional.
It deliberately reports candidates for human review instead of declaring
buttons dead: Qt signal wiring can be indirect, dynamic, or delegated.

Usage:
    python scripts/audit_ui_controls.py --root . --output artifacts/ui-control-audit.json
"""
from __future__ import annotations

import argparse
import ast
import json
from collections import Counter
from pathlib import Path
from typing import Any, Iterable

CONTROL_TYPES = frozenset({
    "QAbstractButton", "QAction", "QCalendarWidget", "QCheckBox", "QComboBox",
    "QDateEdit", "QDateTimeEdit", "QDialogButtonBox", "QDoubleSpinBox",
    "QFontComboBox", "QKeySequenceEdit", "QLineEdit", "QListView",
    "QListWidget", "QMenu", "QPlainTextEdit", "QPushButton", "QRadioButton",
    "QSlider", "QSpinBox", "QStackedWidget", "QTabBar", "QTabWidget",
    "QTableView", "QTableWidget", "QTextEdit", "QTimeEdit", "QToolButton",
    "QTreeView", "QTreeWidget", "QWidgetAction",
})
SIGNAL_NAMES = frozenset({
    "accepted", "activated", "buttonClicked", "cellChanged", "cellClicked",
    "cellDoubleClicked", "clicked", "currentChanged", "currentIndexChanged",
    "currentItemChanged",
    "currentTextChanged", "dateChanged", "dateTimeChanged", "doubleClicked",
    "editingFinished", "itemActivated", "itemChanged", "itemClicked",
    "itemDoubleClicked", "itemSelectionChanged", "linkActivated",
    "rejected", "returnPressed", "selectionChanged", "sliderMoved",
    "stateChanged", "tabBarClicked", "tabBarDoubleClicked", "tabCloseRequested",
    "textChanged",
    "textEdited", "timeChanged", "toggled", "triggered", "valueChanged",
})


def _dotted(node: ast.AST) -> str:
    """Return a stable dotted expression for simple names/attributes."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _dotted(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    if isinstance(node, ast.Call):
        return _dotted(node.func)
    return ""


def _literal_label(call: ast.Call) -> str | None:
    if call.args and isinstance(call.args[0], ast.Constant) and isinstance(call.args[0].value, str):
        return call.args[0].value
    for keyword in call.keywords:
        if keyword.arg in {"text", "title"} and isinstance(keyword.value, ast.Constant):
            if isinstance(keyword.value.value, str):
                return keyword.value.value
    return None


class _ControlVisitor(ast.NodeVisitor):
    def __init__(self, source_path: str):
        self.source_path = source_path
        self.controls: list[dict[str, Any]] = []
        self._connected: set[tuple[str, str, str | None]] = set()
        self._properties: dict[tuple[str, str, str | None], set[str]] = {}
        self._scope: list[str] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._scope.append(node.name)
        self.generic_visit(node)
        self._scope.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._scope.append(node.name)
        self.generic_visit(node)
        self._scope.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def _class_scope(self) -> str:
        return ".".join(name for name in self._scope if name[:1].isupper())

    def _function_scope(self) -> str | None:
        functions = [name for name in self._scope if name.startswith(("__", "_")) or name.islower()]
        return functions[-1] if functions else None

    def visit_Assign(self, node: ast.Assign) -> None:
        if isinstance(node.value, ast.Call):
            kind = _dotted(node.value.func).split(".")[-1]
            if kind in CONTROL_TYPES:
                for target in node.targets:
                    symbol = _dotted(target)
                    if not symbol:
                        continue
                    self.controls.append({
                        "file": self.source_path, "line": node.lineno,
                        "symbol": symbol, "widget": kind,
                        "label": _literal_label(node.value),
                        "scope": ".".join(self._scope),
                        "class_scope": self._class_scope(),
                        "function_scope": self._function_scope(),
                    })
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        if isinstance(node.value, ast.Call):
            kind = _dotted(node.value.func).split(".")[-1]
            if kind in CONTROL_TYPES:
                symbol = _dotted(node.target)
                if symbol:
                    self.controls.append({
                        "file": self.source_path, "line": node.lineno,
                        "symbol": symbol, "widget": kind,
                        "label": _literal_label(node.value),
                        "scope": ".".join(self._scope),
                        "class_scope": self._class_scope(),
                        "function_scope": self._function_scope(),
                    })
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        if isinstance(func, ast.Attribute):
            receiver = _dotted(func.value)
            if func.attr == "connect" and isinstance(func.value, ast.Attribute) and func.value.attr in SIGNAL_NAMES:
                receiver = _dotted(func.value.value)
                if receiver:
                    key = (receiver, self._class_scope(), None) if receiver.startswith("self.") else (
                        receiver, self._class_scope(), self._function_scope()
                    )
                    self._connected.add(key)
            elif receiver and func.attr in {
                "setAccessibleName", "setAccessibleDescription", "setToolTip",
                "setStatusTip", "setShortcut", "setFocusPolicy",
            }:
                key = (receiver, self._class_scope(), None) if receiver.startswith("self.") else (
                    receiver, self._class_scope(), self._function_scope()
                )
                self._properties.setdefault(key, set()).add(func.attr)
        self.generic_visit(node)


def audit_source(source: str, source_path: str = "<memory>") -> list[dict[str, Any]]:
    """Inventory controls in one Python source string without importing it."""
    tree = ast.parse(source, filename=source_path)
    visitor = _ControlVisitor(source_path)
    visitor.visit(tree)
    rows = []
    for control in visitor.controls:
        symbol = control["symbol"]
        if symbol.startswith("self."):
            key = (symbol, control["class_scope"], None)
        else:
            key = (symbol, control["class_scope"], control["function_scope"])
        connected = key in visitor._connected
        properties = visitor._properties.get(key, set())
        control.pop("class_scope", None)
        control.pop("function_scope", None)
        control["signal_status"] = "signal_connection_seen" if connected else "review_connection_not_found"
        if "setAccessibleName" in properties:
            name_evidence = "explicit"
        elif control.get("label"):
            name_evidence = "visible_label"
        elif "setToolTip" in properties or "setStatusTip" in properties:
            name_evidence = "help_text_fallback"
        else:
            name_evidence = "review_candidate"
        control["accessibility"] = {
            "accessible_name": name_evidence,
            "accessible_description": "explicit" if "setAccessibleDescription" in properties else "not_explicit",
            "help_text": "explicit" if properties.intersection({"setToolTip", "setStatusTip"}) else "not_explicit",
            "keyboard_shortcut": "explicit" if "setShortcut" in properties else "not_explicit",
            "focus_policy": "explicit" if "setFocusPolicy" in properties else "default_or_inherited",
        }
        rows.append(control)
    return rows


def iter_python_files(root: Path) -> Iterable[Path]:
    """Yield first-party UI source files, excluding generated/vendor trees."""
    candidates = [root / "main.py", root / "lok_ui_kit.py", root / "modules" / "ui", root / "luna_design"]
    excluded = {"__pycache__", ".git", ".venv", "venv", "vendor", "third_party", "archive", "archived", "tests"}
    seen: set[Path] = set()
    for candidate in candidates:
        if candidate.is_file() and candidate.suffix == ".py":
            resolved = candidate.resolve()
            if resolved not in seen:
                seen.add(resolved)
                yield resolved
        elif candidate.is_dir():
            for path in sorted(candidate.rglob("*.py")):
                if any(part.lower() in excluded for part in path.parts):
                    continue
                resolved = path.resolve()
                if resolved not in seen:
                    seen.add(resolved)
                    yield resolved


def build_report(root: Path) -> dict[str, Any]:
    root = root.resolve()
    controls: list[dict[str, Any]] = []
    parse_errors: list[dict[str, str]] = []
    scanned_files = 0
    for path in iter_python_files(root):
        scanned_files += 1
        try:
            source = path.read_text(encoding="utf-8")
            relative = path.relative_to(root).as_posix()
            controls.extend(audit_source(source, relative))
        except (OSError, UnicodeError, SyntaxError) as error:
            parse_errors.append({"file": str(path), "error": f"{type(error).__name__}: {error}"})

    by_widget = Counter(row["widget"] for row in controls)
    by_status = Counter(row["signal_status"] for row in controls)
    by_file = Counter(row["file"] for row in controls)
    by_accessibility = Counter(
        f"{key}:{value}"
        for row in controls
        for key, value in row.get("accessibility", {}).items()
    )
    return {
        "schema_version": 1,
        "scope": ["main.py", "lok_ui_kit.py", "modules/ui/**/*.py", "luna_design/**/*.py"],
        "scanned_files": scanned_files,
        "control_count": len(controls),
        "counts_by_widget": dict(sorted(by_widget.items())),
        "counts_by_signal_status": dict(sorted(by_status.items())),
        "counts_by_file": dict(sorted(by_file.items())),
        "counts_by_accessibility": dict(sorted(by_accessibility.items())),
        "review_candidates": [row for row in controls if row["signal_status"] == "review_connection_not_found"],
        "controls": controls,
        "parse_errors": parse_errors,
        "limitations": [
            "Static AST evidence only; this report does not prove runtime behavior.",
            "Indirect callbacks, helper factories, Qt Designer files, dynamic attributes and event filters may not be recognized.",
            "review_connection_not_found means inspect manually; it does not mean the control is broken.",
            "The scan covers main.py, lok_ui_kit.py, modules/ui and luna_design; other application modules are outside this UI-focused scope.",
            "Accessibility metadata is reported as static evidence; Qt defaults, inherited labels and runtime translations may provide additional context.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="VEIO repository root")
    parser.add_argument("--output", type=Path, help="Optional JSON report destination")
    args = parser.parse_args()
    report = build_report(args.root)
    payload = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    print(json.dumps({
        "scanned_files": report["scanned_files"],
        "control_count": report["control_count"],
        "counts_by_signal_status": report["counts_by_signal_status"],
        "counts_by_accessibility": report["counts_by_accessibility"],
        "review_candidates": len(report["review_candidates"]),
        "parse_errors": len(report["parse_errors"]),
        "output": str(args.output) if args.output else None,
    }, ensure_ascii=False, indent=2))
    return 1 if report["parse_errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
