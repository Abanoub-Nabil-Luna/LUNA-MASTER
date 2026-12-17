"""Line-count utility: the project's own counter for the expansion report.

Counts lines by extension (py/js/ts/jsx/tsx/html/css/json/md/vue) excluding
caches, venvs, node_modules, build output, .git, and legacy sandboxes, then
prints a breakdown by top-level area plus generated-vs-original split using
the generator manifests.
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # LUNA_MASTER_dev/
EXTENSIONS = {".py", ".js", ".ts", ".tsx", ".jsx", ".html", ".css", ".json", ".md", ".vue"}
EXCLUDE_DIRS = {
    ".git", "__pycache__", ".venv", "venv", "node_modules", ".pytest_cache",
    "dist", "build", "LOK", "self_improvement_data", ".mypy_cache", ".ruff_cache",
}


def iter_files(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        # Skip junction/reparse-point directories: on Windows, os.walk descends
        # into them even with followlinks=False, which can pull entire external
        # trees (e.g. an installed "Program Files" mirror) into the count.
        kept: list[str] = []
        for d in dirnames:
            if d in EXCLUDE_DIRS:
                continue
            full = os.path.join(dirpath, d)
            try:
                attrs = os.lstat(full).st_file_attributes
            except (AttributeError, OSError):
                attrs = 0
            if attrs & 0x400:  # FILE_ATTRIBUTE_REPARSE_POINT
                continue
            kept.append(d)
        dirnames[:] = kept
        for name in filenames:
            path = Path(dirpath) / name
            if path.suffix.lower() in EXTENSIONS:
                yield path


def count_lines(path: Path) -> int:
    n = 1
    try:
        with path.open("rb") as fh:
            while True:
                chunk = fh.read(1 << 20)
                if not chunk:
                    break
                n += chunk.count(b"\n")
    except OSError:
        return 0
    return n


def count(root: Path = ROOT) -> dict:
    per_area: Counter[str] = Counter()
    per_ext: Counter[str] = Counter()
    generated_paths: set[str] = set()
    manifests = ROOT / "scripts" / "generators" / "manifests"
    if manifests.exists():
        for m in manifests.glob("*.json"):
            try:
                data = json.loads(m.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            for entry in data.get("files", []):
                generated_paths.add(entry["path"].replace("\\", "/"))
    total = 0
    generated = 0
    for path in iter_files(root):
        rel = path.relative_to(root).as_posix()
        n = count_lines(path)
        area = path.relative_to(root).parts[0]
        per_area[area] += n
        per_ext[path.suffix.lower()] += n
        total += n
        if rel in generated_paths:
            generated += n
    return {
        "total_lines": total,
        "generated_lines": generated,
        "original_lines": total - generated,
        "by_area": dict(per_area.most_common()),
        "by_extension": dict(per_ext.most_common()),
    }


def main() -> None:
    result = count()
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
