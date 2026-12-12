"""Compact, read-only Python project symbol map inspired by Aider RepoMap.

Uses only Python's standard-library AST. It never imports or executes project code,
does not invoke Git, shell, Tree-sitter, or external indexers, and skips third-party,
virtual-environment, runtime-state, and generated directories by default.
"""
from __future__ import annotations

import ast
import os
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any


DEFAULT_EXCLUDED_DIRS = {
    ".git", ".hg", ".svn", "__pycache__", ".mypy_cache", ".pytest_cache",
    ".ruff_cache", ".venv", "venv", "env", "node_modules", "third_party",
    "vendor", "dist", "build", "generated_media", "logs", "lok_data",
    "study_data", "self_improvement_data", ".loky_backups", ".idea", ".vscode",
}
DEFAULT_EXCLUDED_FILES = {
    ".env", "memory.json", "chat_history.json", "user_profile.json",
    "provider_selection.json", "attachment_memory.json",
}
MAX_FILE_BYTES = 500_000
MAX_FILES = 800
MAX_OUTPUT_CHARS = 18_000
MAX_SYMBOLS_PER_FILE = 24
MAX_METHODS_PER_CLASS = 14


class ProjectMapError(ValueError):
    """Invalid or unsafe project-map request."""


@dataclass
class _FileSymbols:
    path: str
    lines: int
    imports: list[str] = field(default_factory=list)
    symbols: list[dict[str, Any]] = field(default_factory=list)
    references: set[str] = field(default_factory=set)


def _safe_folder(root: Path, folder: str | Path) -> Path:
    raw = str(folder or ".").strip().replace("\\", "/")
    candidate_path = PurePosixPath(raw)
    if candidate_path.is_absolute() or any(part == ".." for part in candidate_path.parts):
        raise ProjectMapError("المجلد يجب أن يكون مسارًا نسبيًا داخل مشروع LUNA.")
    parts = [part for part in candidate_path.parts if part not in ("", ".")]
    if any(part.lower() in DEFAULT_EXCLUDED_DIRS for part in parts):
        raise ProjectMapError("هذا المجلد مستبعد من خريطة المشروع.")
    current = root
    for part in parts:
        current = current / part
        if current.is_symlink():
            raise ProjectMapError("روابط المجلدات الرمزية غير مسموح بفحصها.")
    target = current.resolve(strict=False)
    if target != root and root not in target.parents:
        raise ProjectMapError("المجلد النهائي خارج مشروع LUNA.")
    if not target.exists() or not target.is_dir():
        raise ProjectMapError("مجلد المشروع غير موجود.")
    return target


def _short_doc(node: ast.AST, limit: int = 110) -> str:
    try:
        value = ast.get_docstring(node, clean=True) or ""
    except Exception:
        value = ""
    first = next((line.strip() for line in value.splitlines() if line.strip()), "")
    return " ".join(first.split())[:limit]


def _arg_names(node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    args = node.args
    values = [a.arg for a in args.posonlyargs + args.args]
    if args.vararg:
        values.append("*" + args.vararg.arg)
    values.extend(a.arg for a in args.kwonlyargs)
    if args.kwarg:
        values.append("**" + args.kwarg.arg)
    if values and values[0] in {"self", "cls"}:
        values = values[1:]
    return values[:8]


def _function_record(node: ast.FunctionDef | ast.AsyncFunctionDef) -> dict[str, Any]:
    return {
        "kind": "async " + "function" if isinstance(node, ast.AsyncFunctionDef) else "function",
        "name": node.name,
        "line": int(node.lineno),
        "args": _arg_names(node),
        "doc": _short_doc(node),
        "public": not node.name.startswith("_"),
    }


def _module_record(path: Path, root: Path, max_bytes: int) -> _FileSymbols | None:
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > max_bytes:
            return None
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    try:
        tree = ast.parse(source, filename=str(path), type_comments=True)
    except (SyntaxError, ValueError, RecursionError):
        return None

    relative = path.relative_to(root).as_posix()
    record = _FileSymbols(path=relative, lines=len(source.splitlines()))
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                record.imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            base = "." * int(node.level) + (node.module or "")
            names = ", ".join(alias.name for alias in node.names[:5])
            record.imports.append(f"from {base} import {names}".strip())

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            record.symbols.append(_function_record(node))
        elif isinstance(node, ast.ClassDef):
            methods = [
                _function_record(child)
                for child in node.body
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            record.symbols.append({
                "kind": "class",
                "name": node.name,
                "line": int(node.lineno),
                "bases": [
                    ast.unparse(base)[:60]
                    for base in node.bases[:4]
                ],
                "methods": methods[:MAX_METHODS_PER_CLASS],
                "doc": _short_doc(node),
                "public": not node.name.startswith("_"),
            })
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name) and target.id.isupper():
                    record.symbols.append({
                        "kind": "constant",
                        "name": target.id,
                        "line": int(node.lineno),
                        "public": not target.id.startswith("_"),
                    })

    record.imports = list(dict.fromkeys(record.imports))[:16]
    record.symbols = record.symbols[:MAX_SYMBOLS_PER_FILE]
    defined = {item["name"] for item in record.symbols}
    for item in record.symbols:
        for method in item.get("methods", []):
            defined.add(method["name"])

    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id not in defined:
            record.references.add(node.id)
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                record.references.add(alias.asname or alias.name)
    return record


def build_project_symbol_map(
    project_root: str | Path,
    folder: str | Path = ".",
    *,
    max_files: int = 400,
    max_chars: int = 12_000,
    max_file_bytes: int = MAX_FILE_BYTES,
) -> str:
    """Build a compact Python symbol/dependency map without executing source files."""
    root = Path(project_root).resolve()
    if not root.is_dir():
        raise ProjectMapError("جذر المشروع غير موجود.")
    start = _safe_folder(root, folder)
    file_limit = max(10, min(int(max_files), MAX_FILES))
    char_limit = max(2_000, min(int(max_chars), MAX_OUTPUT_CHARS))
    byte_limit = max(4_096, min(int(max_file_bytes), MAX_FILE_BYTES))

    files: list[Path] = []
    truncated_scan = False
    for current, dirs, names in os.walk(start, followlinks=False):
        current_path = Path(current)
        dirs[:] = sorted(
            name for name in dirs
            if name.lower() not in DEFAULT_EXCLUDED_DIRS
            and not (current_path / name).is_symlink()
        )
        for name in sorted(names):
            candidate = current_path / name
            if candidate.is_symlink() or candidate.name.lower() in DEFAULT_EXCLUDED_FILES:
                continue
            if candidate.suffix.lower() != ".py":
                continue
            files.append(candidate)
            if len(files) >= file_limit:
                truncated_scan = True
                break
        if truncated_scan:
            break

    records: list[_FileSymbols] = []
    parse_errors = 0
    for path in files:
        record = _module_record(path, root, byte_limit)
        if record is None:
            parse_errors += 1
        else:
            records.append(record)

    definitions: dict[str, set[str]] = defaultdict(set)
    for record in records:
        for symbol in record.symbols:
            if symbol["public"]:
                definitions[symbol["name"]].add(record.path)
            for method in symbol.get("methods", []):
                if method["public"]:
                    definitions[method["name"]].add(record.path)

    ref_files: dict[str, set[str]] = defaultdict(set)
    ref_counts: Counter[str] = Counter()
    for record in records:
        for name in record.references:
            if name in definitions and record.path not in definitions[name]:
                ref_files[name].add(record.path)
                ref_counts[name] += 1

    def score(record: _FileSymbols) -> tuple[int, int, int, str]:
        rank = sum(len(ref_files[name]) * 3 + ref_counts[name] for name in definitions
                   if record.path in definitions[name])
        public_count = sum(1 for item in record.symbols if item["public"])
        return rank, public_count, len(record.symbols), record.path

    ranked = sorted(records, key=score, reverse=True)
    lines = [
        "# LUNA Project Symbol Map",
        f"- Folder: {start.relative_to(root).as_posix() if start != root else '.'}",
        f"- Python files scanned: {len(files)}; parsed: {len(records)}; skipped: {parse_errors}",
        "- Method: standard-library AST only; no project code was imported or executed.",
        "- Priority: symbols referenced by other project files, then public API size.",
        "",
    ]
    remaining = char_limit - sum(len(line) + 1 for line in lines)
    included = 0
    for record in ranked:
        file_lines = [
            f"## {record.path} ({record.lines} lines)"
        ]
        if record.imports:
            file_lines.append("imports: " + "; ".join(record.imports[:8]))
        if record.symbols:
            for symbol in record.symbols:
                ref = len(ref_files.get(symbol["name"], set()))
                kind = symbol["kind"]
                row = f"- {kind} {symbol['name']} @L{symbol['line']}"
                if ref:
                    row += f" [referenced by {ref} other file(s)]"
                if symbol.get("args"):
                    row += "(" + ", ".join(symbol["args"]) + ")"
                if symbol.get("bases"):
                    row += " : " + ", ".join(symbol["bases"])
                if symbol.get("doc"):
                    row += " — " + symbol["doc"]
                methods = symbol.get("methods", [])
                if methods:
                    method_parts = []
                    for method in methods[:10]:
                        part = f"{method['name']}@L{method['line']}"
                        if method.get("doc"):
                            part += " — " + method["doc"]
                        method_parts.append(part)
                    row += "\n  methods: " + ", ".join(method_parts)
                file_lines.append(row)
        else:
            file_lines.append("- (no top-level public symbols found)")
        block = "\n".join(file_lines) + "\n\n"
        if len(block) > remaining:
            continue
        lines.append(block.rstrip())
        remaining -= len(block)
        included += 1
        if remaining < 300:
            break

    if truncated_scan:
        lines.append(f"\n[Scan capped at {file_limit} Python files.]")
    if included < len(records):
        lines.append(f"\n[Map clipped to {char_limit} characters; {len(records) - included} parsed file(s) omitted.]")
    result = "\n".join(lines)
    return result[:char_limit]


__all__ = ["ProjectMapError", "build_project_symbol_map"]
