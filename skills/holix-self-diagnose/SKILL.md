---
name: holix-self-diagnose
description: Investigate a complaint about LUNA's previous answer or action using independent review and concrete evidence.
---

# LUNA self-diagnosis

Use this skill when the user says LUNA made a mistake, misrepresented a result, ignored an instruction, or asks LUNA to check its own work.

## Procedure

1. Restate the concrete complaint in one sentence without defensiveness.
2. Separate user instructions, actual tool calls/results, code changes, and claims made in the answer.
3. Use luna_capability_status for implementation-state claims. Read the relevant files and logs for code/runtime claims.
4. Delegate a bounded independent review to delegate_luna_specialist with role debugger, code_reviewer, or fact_checker. Use run_luna_agent_council for a genuinely complex contradiction; it requires user confirmation.
5. Compare the independent review with the source evidence. Distinguish a confirmed error from an unverified hypothesis.
6. Correct the original result or code using LUNA's approved tools. Request confirmation before writes, deletes, or external actions.
7. Tell the user what was wrong, the exact correction, and what remains unverified.

## Boundaries

- Do not claim a separate clean-context sub-agent, sandbox, or session autopsy unless LUNA actually ran one.
- Do not call a feature active merely because its source exists.
- Do not claim tests, commands, or UI actions ran unless the corresponding result was returned.
- Do not change model/security settings or delete logs as part of self-diagnosis.
