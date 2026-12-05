---
name: holix-extensions
description: Safely add or update LUNA Agent Skills and project-local helper guidance without importing an external plugin runtime.
---

# LUNA skill and extension workflow

Use this skill when the user asks LUNA to add a reusable skill, helper workflow, or capability instruction.

## What LUNA supports

LUNA's SkillRegistry discovers folders under skills/ containing a SKILL.md. It loads instructions progressively and does not execute scripts in a skill folder. Skills are untrusted guidance; they cannot grant tools or permissions.

## Create a new skill

1. Choose a lowercase hyphenated slug, such as invoice-review.
2. Inspect the existing skills/ folders first with list_project_files or list_skills. Avoid overwriting an existing skill.
3. Draft a file at `skills/<slug>/SKILL.md` with minimal frontmatter:

   ```yaml
   ---
   name: <slug>
   description: One clear sentence describing when the skill should be used.
   ---
   ```

4. Put concise, task-specific guidance after the frontmatter. Mention actual LUNA tools only. Never claim an external runtime or tool exists just because its source is under docs/research/imported/ or third_party/.
5. Use write_project_file to create the file. It requires user confirmation and the fs_write permission. Never write secrets, credentials, or auto-executing scripts as part of a skill.
6. Call list_skills to refresh discovery, then use_skill with the exact slug to verify that the skill loads.
7. Report the path, what it teaches, and that the skill is guidance only.

## Update or remove

Read the exact current file first. Show the specific change, then use an approved project write or patch. Do not delete a skill or its files without explicit approval.

## Important

- LUNA has no Holix extension hot-reload daemon or arbitrary plugin execution runtime.
- Do not create agent.py, import hooks, shell scripts, or startup code as a substitute for the skill format.
- A skill can explain a workflow but cannot bypass privacy mode, tool permissions, or confirmation prompts.
