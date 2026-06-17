## Context

The current agents mix deterministic control flow with direct tool calls, which makes execution predictable but rigid. This change introduces a shared LLM-orchestrated step loop for all major agents so each step is selected dynamically by the model while preserving existing API contracts, pipelines, and output schemas.

Constraints:
- Keep repository structure stable; avoid unnecessary new folders.
- Avoid external orchestration frameworks.
- Preserve endpoint signatures and orchestrator call paths.
- Keep deterministic fallback behavior where already present.

Stakeholders:
- API consumers expecting unchanged endpoint contracts.
- Developers needing traceable, debuggable agent behavior.

## Goals / Non-Goals

**Goals:**
- Introduce a common execution loop pattern that uses LLM decisions (`thought`, `action`, `input`) to drive one tool call per step.
- Apply this loop to repository analysis, cloud readiness, and tech query agents.
- Add readable per-step logging (step number, thought, action, tool input/output).
- Validate LLM decisions and final outputs with Pydantic.
- Reuse existing tool registry and existing agent output contracts.

**Non-Goals:**
- No endpoint or route redesign.
- No migration to new orchestration frameworks.
- No broad project restructuring.
- No changes to existing final output schemas beyond additive decision-model reuse/extension.

## Decisions

1. Shared internal orchestration helper
- Decision: Add a lightweight shared helper module (or reusable internal class) for the agent loop instead of duplicating loop code in each agent.
- Rationale: Keeps behavior consistent across agents while minimizing repeated code.
- Alternative considered: Implement bespoke loops in each agent.
- Why not chosen: Higher maintenance cost and inconsistent logging/termination behavior.

2. Structured action contract for every LLM step
- Decision: Define a Pydantic model for LLM step decisions with fields `thought`, `action`, and `input`.
- Rationale: Ensures robust parsing and safe dispatch into the tool registry.
- Alternative considered: Parse raw JSON dicts without strict validation.
- Why not chosen: Increases runtime fragility and parsing ambiguity.

3. Tool registry as single execution interface
- Decision: All non-final actions must dispatch through the existing tool registry by action name.
- Rationale: Preserves central tool governance and avoids agent-specific hardcoding.
- Alternative considered: Allow direct utility calls inside agent loops.
- Why not chosen: Breaks consistency and weakens transparency of tool-driven behavior.

4. Step termination via explicit `final_answer`
- Decision: Agents loop until they receive `final_answer` or a bounded step guard is hit.
- Rationale: Supports iterative reasoning while preventing infinite loops.
- Alternative considered: Fixed, per-agent hardcoded step counts.
- Why not chosen: Reduces adaptability and does not generalize to complex queries.

5. Console-first execution tracing
- Decision: Emit structured, readable logs for each step: step index, thought, action, tool input, tool output.
- Rationale: Provides observability without introducing heavy logging infrastructure.
- Alternative considered: No step logs or only debug-level internals.
- Why not chosen: Does not meet transparency requirement.

## Risks / Trade-offs

- [LLM chooses invalid action] -> Mitigation: Validate action name against available tools and return controlled retry/fallback path.
- [Loop does not converge] -> Mitigation: Add max-step guard and deterministic fallback finalization.
- [Reasoning verbosity leaks sensitive data] -> Mitigation: Log only operational fields required by spec (thought/action/input/output), avoid secrets.
- [Behavior drift from prior deterministic flows] -> Mitigation: Preserve existing output schema checks and reuse current recommendation/status utilities.
- [Higher token/latency cost] -> Mitigation: Keep prompts concise, one-tool-per-step policy, and bounded step count.

## Migration Plan

1. Introduce shared LLM step-decision model and execution helper.
2. Refactor `RepositoryAnalysisAgent` to use loop-based tool selection and final schema validation.
3. Refactor `AppCloudReadinessAgent` to use loop-driven policy tool sequence and final structured response validation.
4. Refactor `TechQueryAgent` to use loop-driven intent/evaluation flow while preserving fallback behavior.
5. Update tests for step parsing, loop progression, logging expectations, and parity with prior response semantics.
6. Run focused and full regression tests; roll back by restoring previous deterministic paths if major regressions occur.

Rollback strategy:
- Revert the change branch for agent internals only, preserving unaffected API and spec updates.

## Open Questions

- Should step logs be always-on or environment-gated while still meeting transparency expectations?
- Should max-step limits be uniform across all agents or configurable per agent type?
- For `final_answer`, should each agent enforce additional action-specific schema wrappers before mapping to existing output models?
