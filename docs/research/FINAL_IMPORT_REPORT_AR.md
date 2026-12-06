# Final Import Report — LUNA-MASTER (2026-12-06)

Branch: `main`
Verified HEAD before this additional import: `325a99c860d1504eff5beadb3fb6415908829e77`

## Summary

- Imported reference files under `docs/research/imported/`: **664**
- Distinct imported project folders: **21**
- New project sources added in this final continuation: **OpenVoiceOS, Leon, CrewAI**
- New files added in this continuation: **25**
- All additions are reference/source snapshots, not production integrations. No runtime feature is claimed as enabled.

## Project inventory (file count)

| Project folder | Files |
|---|---:|
| agno | 76 |
| aider | 6 |
| browser-use | 56 |
| crewai | 11 |
| hermes-agent | 35 |
| holix | 68 |
| langgraph | 46 |
| leon | 8 |
| letta | 2 |
| livekit-agents | 121 |
| mem0 | 8 |
| openhands | 7 |
| openhands-sdk | 31 |
| openvoiceos | 6 |
| openwakeword | 6 |
| pipecat | 85 |
| pydantic-ai | 58 |
| pywinauto | 7 |
| qwen-open-computer-use | 9 |
| realtimestt | 9 |
| windows-mcp | 9 |
| **Total** | **664** |

## Final continuation details

### OpenVoiceOS Core — 6 files
Source: https://github.com/OpenVoiceOS/ovos-core (dev)
License: Apache-2.0.
Selected: license, README, skill manager, skill installer and skill upgrades, plus LUNA integration notes.

### Leon — 8 files
Source: https://github.com/Leon-AI/Leon (develop)
License: MIT.
Selected: license, README, skill memory, tool manager/runtime, temporary memory and tool timeout, plus LUNA integration notes.

### CrewAI — 11 files
Source: https://github.com/crewAIInc/crewAI (main)
License: MIT.
Selected: license, README, agent builder, agent executor, crew/task/process orchestration, unified memory and storage backend/factory, plus LUNA integration notes.

## Additional import — OpenHands Software Agent SDK (2026-12-06)

Source: https://github.com/OpenHands/software-agent-sdk  
License: MIT — exact upstream license retained at `docs/research/imported/openhands-sdk/THIRD_PARTY_LICENSE.txt`.  
Pinned upstream commit: `9d2938b70f3b5c71c1d894882dbaa039f08c80af`.

Imported **29 upstream files** covering:
- SDK workspace contracts, local workspace, remote workspace, repository mapping and workspace factory.
- Agent Server Docker runtime: hybrid runtime, mediation, provisioning, proxy, per-conversation container registry, routing and storage.
- Runtime/session/workspace HTTP routing and session protocol.
- Docker, API and Apptainer sandbox usage examples.
- Upstream root/SDK/Agent Server project metadata and README.

Two local records were added alongside the 29 upstream files: an Arabic import note and an upstream pin/provenance manifest. **31 files** were added under `docs/research/imported/openhands-sdk/`. This brings the imported reference inventory from 633 files / 20 project folders to **664 files / 21 project folders**.

**Compatibility / safety boundary:** this is a source reference only. Nothing was added to VEIO/LUNA runtime imports or dependency manifests, and no upstream code was executed. The inspected SDK and Agent Server declare Python `>=3.12`; the Agent Server also brings a substantial Docker/FastAPI/server dependency surface. Its container registry, proxy, credential and workspace operations require a dedicated isolation and permission review before any adaptation. Existing `openhands/` (7 skill/reference files) remains a separate folder and was not overwritten.

## Screening decisions / not imported

- Home Assistant Core: broad home-automation platform; not imported as a whole because its codebase is huge and most integrations are unrelated to LUNA's assistant runtime. Revisit only if LUNA needs specific device/home-control integrations.
- Microsoft AutoGen: repository is archived; retained as a research lead, not copied as a current dependency.
- Open Interpreter: the repository endpoint returned a permanent-move redirect during this pass; no source files were copied without a verified canonical repository/ref.
- No claim is made that the GitHub search universe has been exhausted. This report closes the currently identified candidate set and records the additional screening decisions.

## Safety, licensing and integration status

- Preserve upstream copyright/license/NOTICE files where included.
- Individual model weights, datasets, plugins, optional engines and transitive dependencies may carry separate terms; the code repository license does not automatically license those assets.
- Do not run desktop-control or shell-execution modules unattended. Require explicit user consent for consequential actions, least privilege, audit logs, timeouts, and a recoverable stop mechanism.
- No dependencies were installed; no source was merged into LUNA's production runtime; no feature-level compatibility tests are represented by this import report.
- Before enabling any capability, perform a focused architecture review, dependency/license scan, static analysis, Windows-specific tests and regression suite.

## Count correction

Earlier conversational counts (132/164) were provisional and did not reflect the full recursive repository tree at the time. This report uses a fresh recursive Git tree enumeration and records the verified count of **633 files across 20 imported project folders**.
