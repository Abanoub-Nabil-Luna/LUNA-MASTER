# VEIO Local Skill Authoring Migration

**Date:** 2026-12-13  
**Target:** Windows desktop and local user skills  
**Upstream reference:** LobsterAI Skill Creator, Apache-2.0 curated snapshot  
**VEIO baseline:** existing \`SkillRegistry\`, \`ExtensionManager\`, and read-only \`loky_skill_security\` audit.

## Included implementation

- \`modules/core/features/loky_skill_creator.py\`: local draft creation, bounded eval schema, atomic eval writing, registry-backed manifest validation, read-only security scan, explicit publication, and \`.skill\` packaging.
- \`modules/core/loky_skill_creator.py\`: compatibility module for the existing flat core import conventions.
- \`modules/core/integrations/loky_extensions.py\`: five authoring operations exposed through the existing ExtensionManager.
- \`modules/ui/veio_extensions_center.py\`: new "إنشاء مهارة محلية" workbench inside the existing Skills section.
- \`tests/test_loky_skill_creator.py\`: draft, schema, traversal, validation, publish, registry refresh and packaging tests.
- \`tests/test_extensions_manager.py\`: tests for the end-to-end ExtensionManager workflow.

## Lifecycle

1. Create a draft under \`.drafts/<name>/SKILL.md\`; it is not installed, discovered or activated.
2. Add optional \`evals/evals.json\` containing up to 40 test cases. Each case has a unique positive id, prompt, expected output, optional safe relative fixture paths, and human-readable expectations.
3. Validate the skill manifest through VEIO's current \`SkillRegistry._parse_manifest\` and scan the directory through the existing read-only skill security scanner.
4. Publish only after an explicit UI confirmation. High/critical or incomplete security results require a second human-review confirmation; critical or incomplete scans remain blocked.
5. Optionally create a \`.skill\` archive after validation. The archive excludes evaluation fixtures and never overwrites an existing package.

## Safety boundaries

- No model API calls, agent execution, shell commands, script execution, evaluation-runner execution, or automatic installation.
- Skill content is untrusted guidance and receives no permissions.
- Paths must remain inside the draft; symlinks, hidden files, sensitive files and unsupported file types are rejected.
- Text/code files are limited to 128KB so the existing text scanner can inspect them completely. Bounded PDF/Office/image/audio/video reference assets are supported up to 2MB per file and 3MB total; because the scanner does not inspect binary contents, any such asset forces explicit human review before publication.
- File count, per-file size, total source size, manifest, description, instruction, and archive size are bounded.
- The existing ExtensionManager remains the single skill/plugin manager. This batch does not add another registry or runtime.
- The upstream skill-creator templates/scripts are not copied verbatim; only the Apache-2.0 workflow concepts were adapted.

## Tests

New tests were authored but not executed in this environment. Run on the repository:

\`\`\`powershell
pytest tests/test_loky_skill_creator.py tests/test_extensions_manager.py tests/test_agent_skills.py
ruff check modules/core/features/loky_skill_creator.py modules/core/integrations/loky_extensions.py modules/ui/veio_extensions_center.py tests/test_loky_skill_creator.py tests/test_extensions_manager.py
\`\`\`

The UI also needs a Windows/PySide6 smoke test for create → evals → validate → publish → registry refresh and separate package export.
