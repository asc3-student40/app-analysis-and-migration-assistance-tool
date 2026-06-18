## Context

The codebase currently has three primary agent paths with LLM interaction surfaces: repository analysis synthesis/tool-loop behavior, optional cloud-readiness summary generation, and tech-query orchestration/fallback behavior. These flows already satisfy product behavior and endpoint contracts, but the LLM interaction layer is not uniformly schema-enforced at generation time and depends on manual shaping/validation in some paths.

The refactor must keep behavior identical while improving internal guarantees:
- strict structured generation via Pydantic models
- bounded and validated decision loops
- explicit and uniform failure handling semantics
- clearer step-level observability for debugging and audits

Constraints:
- no business-logic, output-shape, or API contract changes
- no tool-registry/MCP contract changes
- no folder-structure changes or framework additions

## Goals / Non-Goals

**Goals:**
- Standardize all LLM interactions behind Pydantic-enforced models for decisions and final outputs.
- Preserve existing sequential logic, tool invocation order semantics, and deterministic fallbacks.
- Introduce guardrails for step count, allowed actions, validated tool inputs, and safe retry/termination.
- Add consistent per-step logging for thought/action/input/tool-output and terminal outcome.
- Keep the implementation minimal, readable, and test-verified for behavioral parity.

**Non-Goals:**
- Changing policy/evaluation decision rules.
- Changing endpoint payload structure or user-visible phrasing beyond existing behavior.
- Replacing existing tools, registry, or extraction strategies.
- Introducing additional orchestration frameworks or broad architectural rewrites.

## Decisions

1. Add a shared structured decision/output layer in existing agent execution utilities.
- Decision: Use Pydantic models for `AgentDecision` and final output models (`ArchitectureDoc`, `AppCloudReadiness`, `TechQueryResponse`) at generation boundaries.
- Rationale: Centralizes validation and retry semantics while avoiding repeated manual JSON parsing.
- Alternative considered: Keep per-agent manual parse/validate logic.
- Why not chosen: Increases drift risk and inconsistent guardrail behavior.

2. Preserve each agent's existing control-flow contract while wrapping it with guardrails.
- Decision: Keep current logical sequence (tool calls, deterministic paths, fallbacks), but enforce `max_steps`, allowed actions, input validation, and one retry for invalid decision/final output.
- Rationale: Satisfies strict no-regression requirement while improving safety and control.
- Alternative considered: Redesign loops with new planner/executor abstractions.
- Why not chosen: High regression risk and unnecessary scope.

3. Restrict actions to known tools plus `final_answer`.
- Decision: Build allowed action set from existing registered tool names for each agent context and append `final_answer` as the only terminal non-tool action.
- Rationale: Prevents undefined action execution while preserving all currently valid tool actions.
- Alternative considered: Allow free-form action names and fail at dispatch time.
- Why not chosen: Delays error detection and weakens guardrail guarantees.

4. Validate tool input schema before invocation and fail safely.
- Decision: Validate `input` payload shape/type contract before calling any tool; if invalid, retry one decision generation, then terminate safely with existing fallback/error behavior per agent.
- Rationale: Avoids runtime surprises and unsafe tool dispatch while honoring current fallback semantics.
- Alternative considered: Coerce/auto-fix malformed inputs.
- Why not chosen: Could alter behavior and mask model errors.

5. Add step-level observability without changing emitted outputs.
- Decision: Log step number, thought, action, input, tool output summary, retry events, and termination reason via existing runtime logger patterns.
- Rationale: Improves traceability and debugging without contract changes.
- Alternative considered: Minimal error-only logging.
- Why not chosen: Insufficient for diagnosing loop behavior and validation failures.

## Risks / Trade-offs

- [Risk] Structured generation may reject outputs previously accepted by permissive parsing.
  -> Mitigation: One retry policy and preservation of current agent fallback paths; add parity tests.

- [Risk] Additional validation/logging could increase latency slightly.
  -> Mitigation: Keep validation lightweight and logs concise; do not add extra LLM calls beyond defined single retry.

- [Risk] Allowed-action filtering could accidentally omit a currently valid tool action.
  -> Mitigation: Build allowed actions directly from existing registry/tool declarations and cover with tests.

- [Risk] Refactor across multiple agents could introduce subtle divergence.
  -> Mitigation: Keep changes localized to LLM interaction boundaries and add targeted regression tests per agent/orchestrator.

## Migration Plan

1. Introduce shared Pydantic decision/guardrail helper paths in existing agent LLM execution utilities.
2. Refactor repository analysis, cloud readiness, and tech query agents to call the shared structured paths while preserving existing logic branches.
3. Add/adjust tests for schema validation retries, invalid action termination, step-limit behavior, and output parity.
4. Run full test suite and compare key endpoint/agent outputs against existing fixtures/baselines.
5. Rollback strategy: revert agent LLM-interaction-layer commits only; no data migration required.

## Open Questions

- Should `max_steps` be standardized globally (single config) or remain per-agent defaults with shared bounds?
- For retry failure observability, should logs include raw model payload excerpts or only validation error summaries?
- Do any current tool inputs rely on permissive coercion that needs explicit compatibility handling in validators?
