#!/usr/bin/env python3
"""Reproducible source-line inventory for VEIO's first-party desktop UI.

Counts physical, nonblank and comment-bearing source lines separately.
It excludes tests, docs, generated output and vendored dependencies.

Usage:
    python scripts/audit_ui_loc.py --root . --output artifacts/ui-loc-audit.json
"""
from __future__ import annotations

import argparse
import ast
import io
import json
import tokenize
from collections import Counter
from pathlib import Path
from typing import Iterable

UI_ROOTS = ("main.py", "lok_ui_kit.py", "modules/ui", "luna_design")
EXCLUDED_PARTS = frozenset({
    "__pycache__", ".git", ".venv", "venv", "env", "vendor",
    "third_party", "archive", "archived", "tests", "test",
    "docs", "build", "dist", "node_modules", "site-packages",
})


def iter_ui_sources(root: Path) -> Iterable[Path]:
    """Yield each in-scope first-party Python source exactly once."""
    root = root.resolve()
    seen: set[Path] = set()
    for relative in UI_ROOTS:
        candidate = root / relative
        if candidate.is_file() and candidate.suffix == ".py":
            resolved = candidate.resolve()
            if resolved not in seen:
                seen.add(resolved)
                yield resolved
        elif candidate.is_dir():
            for path in sorted(candidate.rglob("*.py")):
                parts = path.relative_to(root).parts
                if any(part.lower() in EXCLUDED_PARTS for part in parts):
                    continue
                resolved = path.resolve()
                if resolved not in seen:
                    seen.add(resolved)
                    yield resolved


def count_source(path: Path, root: Path) -> dict:
    """Count source lines without importing or executing application code."""
    source = path.read_text(encoding="utf-8")
    ast.parse(source, filename=str(path))
    lines = source.splitlines()
    comment_token_lines: set[int] = set()
    try:
        for token in tokenize.generate_tokens(io.StringIO(source).readline:
            if token.type == tokenize.COMMENT:
                comment_token_lines.add(token.start[0])
    except (tokenize.TokenError, IndentationError) as error:
        raise SyntaxError(f"{type(error).__name__}: {error}") from error
    return {
        "file": path.relative_to(root).as_posix(),
        "physical_lines": len(lines),
        "nonblank_lines": sum(1 for line in lines if line.strip()),
        "blank_lines": sum(1 for line in lines if not line.strip()),
        "comment_token_lines": len(comment_token_lines),
    }


def build_report(root: Path) -> dict:
    root = root.resolve()
    files = []
    errors = []
    for path in iter_ui_sources(root):
        try:
            files.append(count_source(path, root))
        except (OSError, UnicodeError, SyntaxError) as error:
            errors.append({
                "file": path.relative_to(root).as_posix(),
                "error": f"{type(error).__name__}: {error}",
            })
    totals = {
        key: sum(item[key] for item in files)
        for key in ("physical_lines", "nonblank_lines", "blank_lines", "comment_token_lines")
    }
    return {
        "schema_version": 1,
        "scope": list(UI_ROOTS),
        "counted_files": len(files),
        "totals": totals,
        "files": sorted(files, key=lambda item: item["file"]),
        "parse_errors": errors,
        "limitations": [
            "Physical and nonblank source lines are not equivalent to logical executable LOC.",
            "Comment-token lines include inline comments; docstrings are source tokens, not comments.",
            "Generated, vendored, test and documentation files are intentionally excluded.",
            "This is a reproducible scope baseline, not a quality or completeness score.",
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
        "counted_files": report["counted_files"],
        "totals": report["totals"],
        "parse_errors": len(report["parse_errors"]),
        "output": str(args.output) if args.output else None,
    }, ensure_ascii=False, indent=2))
    return 1 if report["parse_errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
