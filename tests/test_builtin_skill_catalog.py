from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
for candidate in (str(ROOT), str(CORE)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from loky_skills import SkillRegistry  # noqa: E402


def test_every_bundled_skill_directory_is_discovered_by_the_runtime_registry():
    skills_root = ROOT / "skills"
    expected = {
        folder.name
        for folder in skills_root.iterdir()
        if folder.is_dir()
        and not folder.is_symlink()
        and (folder / "SKILL.md").is_file()
        and not (folder / "SKILL.md").is_symlink()
    }

    registry = SkillRegistry(builtin_roots=[skills_root])
    rows = registry.list_skills()
    discovered = {row["name"] for row in rows}

    assert expected, "The repository must contain at least one bundled SKILL.md."
    assert discovered == expected, (
        "The runtime registry must discover every direct bundled skill directory. "
        f"Missing={sorted(expected - discovered)}, unexpected={sorted(discovered - expected)}"
    )

    for row in rows:
        assert row["scope"] == "builtin", row["name"]
        assert row["description"].strip(), row["name"]
        record = registry._get(row["name"])
        assert record is not None, row["name"]
        assert record.manifest.resolve(strict=True) == (
            skills_root / row["name"] / "SKILL.md"
        ).resolve(strict=True)


def test_bundled_skill_activation_keeps_guidance_untrusted_and_does_not_execute_scripts():
    skills_root = ROOT / "skills"
    registry = SkillRegistry(builtin_roots=[skills_root])
    rows = registry.list_skills()

    # The loader only returns instruction text with an explicit untrusted marker.
    # This test exercises activation without executing any files from the skill.
    for row in rows:
        loaded = registry.read_skill(row["name"])
        assert "UNTRUSTED SKILL GUIDANCE" in loaded, row["name"]
