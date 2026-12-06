# NVIDIA NeMo Fabric — selected agent-adapter references

**Upstream:** https://github.com/NVIDIA/NeMo-Fabric  
**Pinned commit:** `c4083cbb15b36f4a7b83ebee739daaa841092c29` (4 December 2026)  
**License:** Apache-2.0; upstream `LICENSE` retained.  
**Selection:** 14 files covering adapter contract, lifecycle, conformance, Hermes, OpenHands and mini-SWE-agent examples.

## Why we selected it

NeMo Fabric is the newer NVIDIA project for running multiple agent harnesses behind one normalized contract. It supersedes the deprecated NeMo Agent Toolkit for this purpose. Its core idea is valuable to VEIO: keep the app's orchestration interface stable while each harness has a small adapter responsible for translation and execution.

The canonical contract is `fabric.adapter/v1alpha2`. Its minimum adapter lifecycle is:
- `start`: initialize one isolated target runtime.
- `invoke`: execute one request and return a normalized terminal result.
- `stop`: attempt cleanup after success or failure.

Fabric also separates planning/validation from target imports, normalizes artifacts/errors/results, and defines conformance tests.

## Strongest components copied

1. **Adapter contract + execution/conformance tutorials** under `docs/adapter-contract/`: the contract boundary, lifecycle, descriptor, runtime isolation and validation model.
2. **Hermes adapter** under `adapters/python/hermes/`: the richest reference for a production coding-agent harness, including model configuration, instructions, tools, skills, MCP and runtime health. The upstream guide describes SDK and native API/TUI paths.
3. **OpenHands adapter** under `adapters/python/openhands/`: maps model, system instruction, tools, skills, workspace, MCP and per-invocation iteration limits into the OpenHands SDK. Its guide pins a compatible OpenHands/LiteLLM/MCP combination and describes the remaining limitations.
4. **mini-SWE-agent adapter** under `adapters/python/mini-swe-agent/`: a smaller example for implementing the minimum lifecycle without copying a large harness.
5. **Consumer overview**: explains how an existing application uses the Fabric SDK rather than embedding harness-specific launching code.

## How VEIO should use this reference

Do not replace VEIO's current `ToolAgent`, `IntegrationHub`, or permission gate with NeMo Fabric. Instead, use the contract as a design/reference to make a VEIO-owned adapter boundary around its existing agent services. A first adapter should wrap the current VEIO agent (not create a duplicate runtime); the next optional adapters can wrap Hermes or OpenHands after dependency and security review.

Recommended mapping:
- Fabric `start` → allocate a VEIO task/runtime context with cancellation and resource ownership.
- Fabric `invoke` → call the existing Planner/Executor/Verifier path and return one normalized result.
- Fabric `stop` → cancel work, close subprocesses and release resources.
- Descriptor → declare supported tools, capabilities, transport, auth and version constraints.
- Conformance tests → prove cleanup, task isolation, result normalization, failure behavior and permission checks.

## Compatibility and safety boundary

This is a **reference snapshot only**. The selected adapter source files are not standalone and have not been wired into VEIO.

- NeMo Fabric itself targets Python 3.12-3.14 and includes a Rust core plus SDK/CLI/platform components.
- The Hermes adapter has extra constraints and tested combinations, including Hermes Agent v0.22.7 and Relay 0.11 for supported use paths.
- The OpenHands adapter guide pins OpenHands SDK/tools 1.50.0, LiteLLM 1.100.4 and MCP 1.28.1; it notes Python >=3.12 and limitations (including no Relay telemetry, native streaming, interactive confirmation, MCP authentication or per-server MCP filters in the documented initial adapter).
- The minimum mini-SWE adapter is the best first study for an independent implementation. The Hermes/OpenHands adapters are broader references, not drop-in modules.
- MCP server configuration from a harness must still pass through VEIO's central one-use permission gate. Do not allow a third-party adapter to create new permissions.
- Keep tool results and harness output untrusted. Require explicit approval for writes, shell, browser, network and other consequential actions.

No dependencies were installed, no Rust services or platform components were copied, and no NeMo Fabric runtime is imported by VEIO.
