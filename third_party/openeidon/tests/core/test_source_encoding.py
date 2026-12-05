"""No source file may contain Cyrillic damaged by a wrong codepage.

UTF-8 bytes read as cp1251 turn "включи музыку" into "РІРєР»СЋС‡Рё
РјСѓР·С‹РєСѓ". That is not a cosmetic problem: eleven such lines sat inside
intent checks and a regex, so every Russian shortcut they guarded was dead
code — the strings could never match what a user types.

The check runs over tracked sources, so it also catches the damage being
reintroduced by an editor saving in the wrong encoding.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
EXTENSIONS = {".py", ".ts", ".tsx", ".json", ".md", ".toml", ".yml", ".yaml"}

#: cp1251 maps bytes 0x80-0xBF to these; ordinary Russian text has no use
#: for them, so a cluster of them means the text went through that codepage.
ARTEFACTS = frozenset("ЂЃ‚ѓ„…†‡€‰Љ‹ЊЌЋЏђ‘’“”•–—™љ›њќћџЎўЈ¤Ґ¦§Ё©Є«¬®Ї°±Ііґµ¶·№є»јЅѕї")


def _tracked_sources() -> list[Path]:
    listing = subprocess.run(
        ["git", "ls-files"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    this_file = Path(__file__).resolve()
    return [
        path
        for rel in listing
        if (path := REPO_ROOT / rel).suffix in EXTENSIONS
        # This module quotes the damage on purpose, as examples.
        and path.resolve() != this_file
    ]


def _artefacts(text: str) -> int:
    return sum(1 for ch in text if ch in ARTEFACTS)


def _repaired(line: str) -> str | None:
    """What the line was meant to say, or None when it is not damaged."""
    before = _artefacts(line)
    if before < 2:
        return None
    try:
        candidate = line.encode("cp1251").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return None
    cyrillic = sum(1 for ch in candidate if "А" <= ch <= "я")
    if _artefacts(candidate) < before and cyrillic >= 3:
        return candidate
    return None


def test_repository_has_tracked_sources_to_check():
    """Guard the guard: an empty file list would make the test vacuous."""
    assert len(_tracked_sources()) > 100


def test_no_source_contains_miscoded_cyrillic():
    damaged: list[str] = []
    for path in _tracked_sources():
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            fixed = _repaired(line)
            if fixed is not None:
                rel = path.relative_to(REPO_ROOT).as_posix()
                damaged.append(
                    f"{rel}:{lineno}\n"
                    f"    is:     {line.strip()[:70]}\n"
                    f"    should: {fixed.strip()[:70]}"
                )

    assert not damaged, (
        "source text was decoded through the wrong codepage:\n" + "\n".join(damaged)
    )


@pytest.mark.parametrize(
    "damaged,expected",
    [
        ("РІРєР»СЋС‡Рё РјСѓР·С‹РєСѓ", "включи музыку"),
        ("РѕС‚РєСЂРѕР№", "открой"),
        ("СЃР»СѓС‡Р°Р№РЅ", "случайн"),
    ],
)
def test_detector_recognises_known_damage(damaged, expected):
    """The detector must actually fire on the forms that were found."""
    assert _repaired(damaged) == expected


@pytest.mark.parametrize(
    "healthy",
    [
        "включи музыку",
        "lower.includes('открой ютуб')",
        "plain ascii line",
        "смешанный текст with english",
        "«кавычки» и — тире",
    ],
)
def test_detector_leaves_healthy_text_alone(healthy):
    assert _repaired(healthy) is None
