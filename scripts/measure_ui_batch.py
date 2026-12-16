#!/usr/bin/env python3
"""Measure newly added production UI code lines in a Git diff.

Only first-party UI runtime sources are counted. Tests, docs, blank lines,
comments, generated code and vendored code do not contribute to the 10k gate.

Example:
    python scripts/measure_ui_batch.py --base origin/main --head HEAD --minimum 10000
"""
from __future__ import annotations

import argparse
import ast
import io
import json
import re
import subprocess
import sys
import tokenize
from collections import defaultdict
from pathlib import Path
from typing import Iterable

UI_ROOTS = ("main.py", "lok_ui_kit.py", "modules/ui/", "luna_design/")
SOURCE_SUFFIXES = {".py", ".qss", ".css", ".js", ".jsx", ".ts", ".tsx", ".html", ".qml"}
EXCLUDED_PARTS = {
    "tests", "test", "docs", "vendor", "third_party", "node_modules",
    "dist", "build", "generated", "__pycache__", ".venv", "venv",
}
PYTHON_IGNORED_TOKENS = {
    tokenize.ENCODING, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT,
    tokenize.DEDENT, tokenize.COMMENT, tokenize.ENDMARKER,
}


class BatchMeasureError(RuntimeError):
    """Raised when a diff or source file cannot be measured safely."""


def is_ui_production_path(path: str) -> bool:
    normalized = path.replace("\\", "/").lstrip("./")
    parts = set(normalized.split("/"))
    if parts.intersection(EXCLUDED_PARTS):
        return False
    if Path(normalized).suffix.lower() not in SOURCE_SUFFIXES:
        return False
    return normalized in {"main.py", "lok_ui_kit.py"} or normalized.startswith(
        ("modules/ui/", "luna_design/")
    )


def parse_added_lines(diff_text: str) -> dict[str, set[int]]:
    """Parse unified diff and return added new-file line numbers per path."""
    result: dict[str, set[int]] = defaultdict(set)
    current_path: str | None = None
    new_line = 0
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            current_path = line[6:]
            continue
        if line.startswith("+++ ") or line.startswith("--- "):
            continue
        if line.startswith("@@"):
            match = re.search(r"\+(\d+)(?:,(\d+))?\s+@@", line)
            if not match:
                raise BatchMeasureError(f"unrecognized diff hunk header: {line}")
            new_line = int(match.group(1))
            continue
        if current_path is None:
            continue
        if line.startswith("+") and not line.startswith("+++"):
            result[current_path].add(new_line)
            new_line += 1
        elif line.startswith(" "):
            new_line += 1
        # Removed lines do not advance the new-file line counter.
    return dict(result)


def _docstring_lines(tree: ast.AST) -> set[int]:
    lines: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        body = getattr(node, "body", None)
        if not isinstance(body, list) or not body:
            continue
        first = body[0]
        if (
            isinstance(first, ast.Expr)
            and isinstance(first.value, ast.Constant)
            and isinstance(first.value.value, str)
        ):
            start = getattr(first.value, "lineno", first.lineno)
            end = getattr(first.value, "end_lineno", start)
            lines.update(range(start, end + 1))
    return lines


def python_code_lines(source: str, filename: str = "<source>") -> set[int]:
    """Return Python lines containing executable/source tokens, excluding comments and docstrings."""
    try:
        tree = ast.parse(source, filename=filename)
        ignored_docstrings = _docstring_lines(tree)
        code_lines = set()
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type not in PYTHON_IGNORED_TOKENS and token.start[0] not in ignored_docstrings:
                code_lines.add(token.start[0])
        return code_lines
    except (SyntaxError, tokenize.TokenError, IndentationError) as error:
        raise BatchMeasureError(f"cannot parse {filename}: {error}") from error


def _non_python_code_lines(source: str, suffix: str) -> set[int]:
    """Count nonblank non-comment lines for QSS/CSS/JS/HTML/QML source."""
    code: set[int] = set()
    in_block_comment = False
    in_html_comment = False
    for number, line in enumerate(source.splitlines(), 1):
        stripped = line.strip()
        if not stripped:
            continue
        if in_html_comment:
            if "-->" in stripped:
                in_html_comment = False
                tail = stripped.split("-->", 1)[1].strip()
                if tail and not tail.startswith(("//", "/*")):
                    code.add(number)
            continue
        if in_block_comment:
            if "*/" in stripped:
                in_block_comment = False
                tail = stripped.split("*/", 1)[1].strip()
                if tail and not tail.startswith(("//", "<!--")):
                    code.add(number)
            continue
        if stripped.startswith("<!--"):
            if "-->" not in stripped:
                in_html_comment = True
            else:
                tail = stripped.split("-->", 1)[1].strip()
                if tail and not tail.startswith(("//", "/*")):
                    code.add(number)
            continue
        if stripped.startswith("/*"):
            if "*/" not in stripped:
                in_block_comment = True
            else:
                tail = stripped.split("*/", 1)[1].strip()
                if tail and not tail.startswith(("//", "<!--")):
                    code.add(number)
            continue
        if stripped.startswith("//") or stripped.startswith("-->"):
            continue
        code.add(number)
    return code


def count_added_code_lines(path: str, source: str, added_lines: Iterable[int]) -> int:
    suffix = Path(path).suffix.lower()
    if suffix == ".py":
        code_lines = python_code_lines(source, path)
    else:
        code_lines = _non_python_code_lines(source, suffix)
    return len(set(added_lines).intersection(code_lines))


def git_diff(root: Path, base: str, head: str) -> str:
    command = [
        "git", "diff", "--no-ext-diff", "--find-renames=90%", "--unified=0",
        f"{base}...{head}", "--",
        "main.py", "lok_ui_kit.py", "modules/ui", "luna_design",
    ]
    try:
        result = subprocess.run(
            command, cwd=root, check=False, capture_output=True, text=True,
            encoding="utf-8", errors="replace",
        )
    except OSError as error:
        raise BatchMeasureError(f"could not execute git diff: {error}") from error
    if result.returncode:
        raise BatchMeasureError(result.stderr.strip() or "git diff failed")
    return result.stdout


def build_report(root: Path, base: str, head: str, minimum: int = 10000) -> dict:
    root = root.resolve()
    diff_text = git_diff(root, base, head)
    added = parse_added_lines(diff_text)
    files = []
    for path, line_numbers in sorted(added.items()):
        if not is_ui_production_path(path):
            continue
        source_path = root / path
        try:
            source = source_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            raise BatchMeasureError(f"cannot read {path}: {error}") from error
        count = count_added_code_lines(path, source, line_numbers)
        files.append({
            "file": path,
            "added_diff_lines": len(line_numbers),
            "added_code_lines": count,
        })
    total = sum(item["added_code_lines"] for item in files)
    return {
        "schema_version": 1,
        "base": base,
        "head": head,
        "minimum_required_code_lines": minimum,
        "added_production_ui_code_lines": total,
        "meets_minimum": total >= minimum,
        "counted_files": len(files),
        "files": files,
        "exclusions": [
            "Tests, docs, generated files, vendored code, blank lines and comment-only lines.",
            "Python docstrings are excluded from executable source-line counts.",
            "Only main.py, lok_ui_kit.py, modules/ui and luna_design are in scope.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--minimum", type=int, default=10000)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    if args.minimum < 1:
        parser.error("--minimum must be positive")
    try:
        report = build_report(args.root, args.base, args.head, args.minimum)
    except BatchMeasureError as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 2
    payload = json.dumps(report, ensure_ascii=False, indent=2) + "\\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    print(json.dumps({
        "base": report["base"],
        "head": report["head"],
        "minimum": report["minimum_required_code_lines"],
        "added_production_ui_code_lines": report["added_production_ui_code_lines"],
        "meets_minimum": report["meets_minimum"],
        "counted_files": report["counted_files"],
        "output": str(args.output) if args.output else None,
    }, ensure_ascii=False, indent=2))
    return 0 if report["meets_minimum"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
