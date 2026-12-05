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

## Not included in this iteration

This version discovers and reads local skills only. It does not download skills from GitHub or the internet, install ZIP bundles, or provide a trust/install UI. Those operations need a trusted source, a file preview, and explicit confirmation before writing into user directories.
