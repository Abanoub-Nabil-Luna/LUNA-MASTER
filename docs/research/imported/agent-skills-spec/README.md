# Agent Skills — official specification and skill-quality references

- Upstream: https://github.com/agentskills/agentskills
- Pinned commit: `83021e2be457a9b6679148719c1f6074f0ad975e` (2026-11-04)
- Code license: Apache-2.0; documentation license: CC-BY-4.0 (the exact documentation license is retained at `upstream/DOCS_LICENSE.txt`).
- Imported upstream documents: specification, quickstart, best practices, evaluation guidance, and script guidance.

## Why these files were selected

VEIO already has a local `SkillRegistry` that reads SKILL.md frontmatter, uses progressive disclosure, bounds resource reads, treats instructions as untrusted, and never executes bundled scripts. Replacing it with the upstream demonstration library would be a mistake: upstream explicitly describes `skills-ref` as a reference/demo library, not production software, and it adds dependencies.

The authoritative format specification and the guidance on authoring/evaluating skills fill a documentation gap. They provide a source of truth for compatibility audits and later skill-quality evaluation without introducing a second loader.

## Integration boundary

Reference-only. No third-party skill loader, script runner, or runtime dependency has been added. VEIO's existing permission model remains authoritative; `allowed-tools` metadata does not grant permissions.
