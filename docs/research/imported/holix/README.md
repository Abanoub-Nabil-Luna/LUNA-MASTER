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
