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

## Additional Holix source snapshots: subagents, skills, and cron

All files below are reference-only snapshots, not activated in LUNA runtime.

### Subagent orchestration
- Manager, orchestrator, supervisor, spawn, description-based agents, fork and reactive-agent files provide delegation, supervision, launch, and creation patterns.
- Registry, runtime registry, store, and session-document files provide state, persistence, and runtime registration patterns.
- Communication, interaction, events, and prompt files provide interaction patterns.
- Background claims, step limits, base contracts, and resolution helpers provide lifecycle support.

### Skill learning and improvement
- Generator, learn, and self-improve files cover skill generation and learning.
- Curator, quality, lifecycle, proposal, and assignments cover curation, quality gates, proposals, and assignment.

### Cron / scheduled task engine
- Active runs, auto-create, delivery, discovery, expressions, gate, history, natural-language intent, notifier, runner, schedule parsing, and session synchronization.

Source: https://github.com/javded-itres/Holix (MIT license already preserved above).
These modules rely on Holix-specific graph, storage, CLI, and tool interfaces. Adapt only after
comparing LUNA's existing agent loop, memory, permission gate, atomic storage, and scheduler.
Review shell execution, process management, network access, and workspace boundaries before
runtime adoption.

## Additional Holix source snapshots: layered memory and vault

Reference-only memory modules added:
- Episodic, semantic, procedural, and strategic memory implementations.
- Memory review, summarization, session search, and tool-content extraction.
- Memory facade and long-term-memory interfaces.
- Vector backend and vector protocol abstractions.
- Encrypted memory-vault implementation (`core__crypto__memory_vault.py`).

These modules are not activated. Review retention, consent/deletion semantics, encryption-key
handling, vector-store dependencies, and any sensitive-data processing before adapting them.
Compare against LUNA's current dialog, daily, semantic, and adaptive memory implementations
to avoid duplicating capabilities or weakening existing privacy controls.
