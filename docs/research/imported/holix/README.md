# Holix imported skill references

Source repository: https://github.com/javded-itres/Holix
Source license: MIT (see THIRD_PARTY_LICENSE.txt).

These files are imported as **reference material only**. They are deliberately stored under
`docs/research/imported/`, not in LUNA's active `skills/` registry: their instructions call
Holix-specific tools and commands that are not guaranteed to exist in LUNA. Review, adapt,
and test them before activating any portion.

Imported source files:
- `holix-subagents.SKILL.md` — lifecycle patterns for delegated/background agents, monitoring,
  question routing, and confirmations.
- `holix-sdd-propose.SKILL.md` — specification-first workflow, understanding gate, task sizing,
  dependency-aware task decomposition, and review gate.
- `holix-self-diagnose.SKILL.md` — independent session-audit procedure and honesty checks.
- `web-researcher.SKILL.md` — delegated web-research workflow.

No Holix runtime code or commands were installed by this import.

Additional imported references:
- `holix-cron.SKILL.md` — recurring task scheduling, gateway lifecycle, run history, and schedule parsing workflow.
- `holix-extensions.SKILL.md` — drop-in extension architecture, operator authorization, reload, and quarantine patterns.

These two files are also reference-only; their Holix commands and APIs are not installed in LUNA.

## Additional source snapshots (reference-only)

The following small Holix source modules were added for direct comparison and later
adaptation. They are intentionally not in LUNA's import path:

- `source/core__cron__scheduler.py`, `source/core__cron__store.py`,
  `source/core__cron__models.py`: global cron loop, job persistence, and data model.
  Note: the source store uses direct JSON writes; LUNA's atomic store may be safer.
- `source/core__mcp__validate.py`: filesystem-root validation and exception formatting.
- `source/core__security__permissions.py`: API-key permission and profile allowlist checks.
- `source/core__skills__dedup.py`: near-duplicate skill-name detection.

All are from the MIT-licensed Holix repository above. Treat as comparative source, not
drop-in code; check LUNA's existing security gate, atomic storage, and tool contracts first.
