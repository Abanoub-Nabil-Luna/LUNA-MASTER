# Hermes Agent source references

Source repository: https://github.com/NousResearch/hermes-agent
Source license: MIT (see THIRD_PARTY_LICENSE.txt).

The following upstream source files are preserved as **reference-only snapshots** under
`docs/research/imported/`. They are not imported into LUNA's runtime and must not be
treated as drop-in modules. Review dependencies, thread/lifecycle semantics, security
boundaries, and tests before adapting.

- `periodic_scheduler.py`: single shared timer thread, heap-based scheduling, callback
  isolation, cancellation, and no-overlap semantics.
- `subagent_lifecycle.py`: immutable public contracts for subagent launch/status/result,
  bounded metadata/results, cancellation states, and lifecycle registry.
- `skill_bundles.py`: grouping multiple skills behind one command, content-digest cache
  invalidation, and safe YAML parsing.

The upstream `skill_preprocessing.py` was deliberately **not** copied: it supports inline
shell execution from skill text, which is not appropriate to transplant without a separate
security design and explicit sandboxing.

## Additional Hermes source snapshots (subagents, monitoring, memory)

These files were imported as reference-only snapshots; they are not wired into LUNA runtime
and have not been dependency-adapted or tested in LUNA.

### Background subagents
- `agent__subagents__background.py`: long-running/background execution and lifecycle.
- `agent__subagents__auto_resume.py`, `agent__subagents__resumable.py`,
  `agent__subagents__continuation.py`: resume, recovery, and continuation flows.
- `agent__subagents__batch.py`, `agent__subagents__registry.py`,
  `agent__subagents__routes.py`: batch orchestration, tracking, and routing.
- `agent__subagents__progress.py`, `agent__subagents__live_log.py`,
  `agent__subagents__results.py`: progress, live logs, and result collection.
- `agent__subagents__redaction.py`, `agent__subagents__output_schema.py`,
  `agent__subagents__recovery_hints.py`: output safety, result validation, and recovery hints.
- `agent__subagents__sessions.py`, `agent__subagents__toolsets.py`,
  `agent__subagents__tuning.py`, `agent__subagents__worker_ledger.py`,
  `agent__subagents__worktree.py`, `agent__subagents____init__.py`: supporting patterns.

### Monitoring and memory
- `agent__monitoring__cron_health.py`, `agent__monitoring__memory_health.py`: diagnostics.
- `agent__memory_context.py`, `agent__memory_provider.py`,
  `agent__memory_manager_tools.py`: memory context, provider, and tool interfaces.

Source: https://github.com/NousResearch/hermes-agent
License: MIT; original license is preserved at `THIRD_PARTY_LICENSE.txt`.

Review dependencies, process isolation, cancellation, worktree handling, persistence,
redaction, and permission boundaries before adapting any module into LUNA.

### Additional Hermes subagent and memory modules
- `agent__subagents__child_run.py`, `agent__subagents__config.py`,
  `agent__subagents__prefix_gate.py`: child-run execution, configuration, and dispatch gating.
- `agent__memory_manager.py`, `agent__memory_caller_scope.py`,
  `agent__agent_init_memory_provider.py`: memory orchestration, caller scoping, and initialization.
These are reference-only and depend on Hermes runtime abstractions; do not import directly.
