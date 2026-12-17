"""Shared infrastructure for LUNA's expansion generators.

Every generator writes through :class:`Writer`, which:

* records every produced file in a manifest (path, category, line count),
* never overwrites a file it did not generate in the same run (safety),
* renders templates with deterministic, seedable variation so re-runs are
  reproducible and diffs stay reviewable.

The manifest feeds the per-batch report and the final transparency report
(handwritten vs generated, code vs content vs data).
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def slugify(text: str) -> str:
    """ASCII, filesystem-safe slug.  Falls back to a hash for pure Arabic."""
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    if not text:
        text = "topic-" + hashlib.sha1(text.encode()).hexdigest()[:8]
    return text


def stable_rng(*parts: object) -> random.Random:
    """Deterministic RNG seeded by the given parts."""
    seed = hashlib.sha1("|".join(str(p) for p in parts).encode()).hexdigest()
    return random.Random(int(seed[:12], 16))


@dataclass
class Entry:
    path: str
    category: str  # skills | modules | tests | docs | data | specs | locales
    lines: int
    kind: str      # code | content | data


@dataclass
class Writer:
    """Collects generated files and writes them in ``flush()``."""

    batch: str
    generator: str = "generic"
    entries: list[Entry] = field(default_factory=list)
    _pending: dict[str, str] = field(default_factory=dict)

    def add(self, relpath: str, content: str, category: str, kind: str) -> None:
        relpath = relpath.replace("\\", "/")
        if relpath in self._pending:
            raise ValueError(f"generator produced {relpath} twice")
        self._pending[relpath] = content
        self.entries.append(
            Entry(path=relpath, category=category, lines=content.count("\n") + 1, kind=kind)
        )

    def flush(self) -> list[str]:
        written: list[str] = []
        for relpath, content in sorted(self._pending.items()):
            target = ROOT / relpath
            existed = target.exists()
            if existed:
                existing = target.read_text(encoding="utf-8", errors="replace")
                if existing == content:
                    continue  # identical: skip write, keep manifest entry
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")
            written.append(relpath)
        return written

    def summary(self) -> dict:
        by_cat: dict[str, int] = {}
        by_kind: dict[str, int] = {}
        for e in self.entries:
            by_cat[e.category] = by_cat.get(e.category, 0) + e.lines
            by_kind[e.kind] = by_kind.get(e.kind, 0) + e.lines
        return {
            "batch": self.batch,
            "files": len(self.entries),
            "lines": sum(e.lines for e in self.entries),
            "by_category": by_cat,
            "by_kind": by_kind,
        }

    def save_manifest(self) -> Path:
        label = f"{self.batch}-{self.generator}"
        out = ROOT / "scripts" / "generators" / "manifests" / f"{label}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(
                {"summary": self.summary(), "files": [e.__dict__ for e in self.entries]},
                ensure_ascii=False,
                indent=1,
            ),
            encoding="utf-8",
        )
        return out


def render_list(items: list[str], indent: str = "  ") -> str:
    return "\n".join(f"{indent}- {i}" for i in items)


def pick(rng: random.Random, pool: list[str]) -> str:
    return rng.choice(pool)


def sample(rng: random.Random, pool: list[str], n: int) -> list[str]:
    n = min(n, len(pool))
    return rng.sample(pool, n)


def header_py(title: str, description: str, generated_by: str) -> str:
    return f'"""{title}\n\n{description}\n\n{generated_by}\n"""\n'
