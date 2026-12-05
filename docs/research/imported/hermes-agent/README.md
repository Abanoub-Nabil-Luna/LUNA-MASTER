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
