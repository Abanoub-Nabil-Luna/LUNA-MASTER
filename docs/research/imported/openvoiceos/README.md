# OpenVoiceOS Core — LUNA reference import

- Upstream: https://github.com/OpenVoiceOS/ovos-core (dev)
- License: Apache-2.0; upstream LICENSE retained.
- Scope: skill lifecycle, installation, upgrades and skill manager.
- Imported: 2026-12-05.

Selected skill-management concepts are implemented in LUNA's own `modules/core/loky_skills.py::SkillRegistry` and connected to ToolAgent tools in `main.py`. LUNA discovers the seven bundled skills plus user-installed skills, loads one instruction set on demand, and keeps scripts inert. The upstream OpenVoiceOS skill installer, message bus, plugin manager, upgrade engine and packaging are not run inside LUNA.