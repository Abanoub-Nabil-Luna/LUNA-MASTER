---
name: holix-sdd-propose
description: Plan non-trivial LUNA code and product changes with a written proposal, design, requirements, and verifiable tasks before editing.
---

# Specification-first change workflow for LUNA

Use this skill for a feature, API, schema, architecture, or multi-file change. Small fixes do not need a full proposal.

## Before writing a plan

1. List the relevant project files and read the entry points, tests, and current documentation.
2. Search for existing requirements, architecture decisions, reports, and previous changes. Do not ask the user for facts already present in the repository.
3. Map affected symbols and dependencies with project_symbol_map when useful.
4. Separate confirmed repository facts, assumptions, and decisions still needing the user's input.

## Create a change proposal

Use a concise specification with these sections:

- Problem / outcome — what changes for the user
- Current behavior — evidence from the repository
- Requirements — observable behavior and acceptance scenarios
- Design — affected modules, data flow, interfaces, security, migration and rollback
- Tasks — small ordered tasks, each with a validation step
- Risks — compatibility, privacy, performance, licensing and external setup

Use write_project_file to save a proposal only after user approval. Keep it under the LUNA project root, for example docs/specs/changes/<slug>/proposal.md.

## Implementation gate

1. Do not edit code until the user authorizes implementation or explicitly asks to proceed.
2. Inspect every related file before choosing an existing implementation. If two sources have complementary strengths, create a third LUNA-native design that combines the safe, useful parts.
3. Keep source attribution and license notes for adopted ideas.
4. Run the narrowest relevant tests, then broader tests. Report tests as executed, skipped, failed, or not run; never invent a result.
5. Do not merge a change merely because the code was committed.
