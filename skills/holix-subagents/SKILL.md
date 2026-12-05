---
name: holix-subagents
description: Delegate complex work to LUNA specialist agents and synthesize their bounded results.
---

# LUNA specialist delegation

Use this skill when the user explicitly asks for delegation, or when a complex task benefits from an independent specialist review.

## Available mechanisms

- delegate_luna_specialist: run one bounded task using a named LUNA specialist role.
- run_luna_agent_council: run a task through up to three selected specialists and return a synthesized review. This is a costly model operation and always asks for confirmation.

Useful roles include researcher, coder, debugger, analyst, architect, security_auditor, code_reviewer, qa_engineer, writer, planner, and fact_checker.

## Delegation method

1. Define one outcome, a bounded scope, important constraints, and what counts as done.
2. Delegate the smallest useful task to one specialist. Include only the relevant context, not the entire conversation.
3. For architecture, security, or high-impact code decisions, ask a second specialist or use the council.
4. Compare outputs with files, tests, and external evidence. A specialist answer is a suggestion, not proof.
5. Integrate the results into one LUNA answer. Preserve disagreements and unresolved issues.

## Boundaries

- These specialist calls currently run synchronously inside LUNA's tool-agent task. Do not promise that work continues in the background after the reply.
- Use the existing LUNA permission system for every file write, browser click, shell command, or network call.
- Never pass credentials, private user data, or unnecessary memory to a specialist.
- Do not invent wait_subagent_result, terminate_subagent, or Holix gateway commands; those upstream tools are not part of LUNA.


## Privacy mode

Specialist delegation and council calls use LUNA's configured model router and may send task text to a cloud provider. They are intentionally unavailable while LUNA's private mode filters out non-local tools. Keep sensitive personal or project details out of delegated context unless the user has explicitly allowed the selected model provider.
