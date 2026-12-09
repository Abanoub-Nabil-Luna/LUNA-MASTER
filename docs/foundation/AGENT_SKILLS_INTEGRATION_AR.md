# Agent Skills in LUNA — implementation and security boundaries

## Status

LUNA implements the open Agent Skills directory format built around a folder containing SKILL.md. Loading is progressive:

1. Discovery: name and description only.
2. Activation: read the full SKILL.md body only when the agent selects a relevant skill.
3. Resources: read one text file from references/ or assets/ only when requested.

## Discovery locations

- Bundled with the app: skills/ inside the LUNA application directory.
- User-level: ~/.agents/skills/, ~/.claude/skills/, and ~/.luna/skills/.
- Project-level: .agents/skills/ and .claude/skills/ inside the project, disabled by default until a future explicit trust control is added.

Name-collision precedence is built-in, then user, then trusted project. Higher-precedence entries replace lower-precedence entries and produce a diagnostic.

## Compatibility

The loader accepts only the standard frontmatter fields: name, description, license, compatibility, metadata, and allowed-tools. It uses yaml.safe_load, requires the name to match the directory, and skips malformed YAML, unknown fields, missing descriptions, and invalid names with a diagnostic.

## Security model

- Skills are untrusted guidance, not authority or permission grants.
- allowed-tools is metadata only; it does not add permissions or bypass luna_gate.
- Files under scripts/ are never executed and are not exposed by the resource reader.
- Text resources are limited to one-level files under references/ or assets/. Path traversal, symbolic links, binary files, and oversized files are rejected.
- Project-provided skills are not loaded by default because an untrusted repository could inject instructions into the agent.
- Every file write, shell execution, and network call remains subject to LUNA's existing central permission gate.

## Extension Center update

The VEIO Extensions Center now provides a reviewed GitHub installation flow for user-level Agent Skills:

1. It accepts HTTPS links from github.com pointing to a repository or a specific folder containing SKILL.md.
2. It downloads a bounded codeload archive, rejects symlinks and path traversal, and selects only the requested skill folder.
3. It validates the manifest with the same SkillRegistry parser and performs the existing read-only heuristic security audit before installation.
4. Installation is explicit and atomic. Critical/unknown audit results are rejected; high-risk or incomplete scans require an additional confirmation.
5. The installed skill is added to the existing user skill root and becomes visible after SkillRegistry.refresh(). The current LUNA capability runtime already consumes this registry.
6. User-installed skills can be removed from the Extensions Center; bundled and project skills cannot be removed there.

The manager never executes package lifecycle scripts, bundled scripts, setup.py, or pip. Files in scripts/ remain inert. It keeps source provenance in .veio-extension.json. The manager limits downloads, file counts, individual file sizes, total skill size, and supported text file types.

## Explicitly unsupported

This release does not install native Python plugins or execute third-party package code inside the VEIO process. Such plugins would run with the application's permissions and must wait for a separate-process sandbox, resource limits, permission broker, and Windows lifecycle tests. It also does not trust project-provided skill folders automatically.
