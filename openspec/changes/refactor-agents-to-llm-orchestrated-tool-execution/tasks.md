## 1. Shared Orchestration Foundation

- [x] 1.1 Add a reusable LLM step-decision Pydantic model (`thought`, `action`, `input`) for agent action parsing.
- [x] 1.2 Implement a shared execution-loop helper that accepts input state, available tool names, and a tool-dispatch callback.
- [x] 1.3 Add max-step guard and controlled fallback termination path for non-converging loops.
- [x] 1.4 Add readable step logging in the helper for step number, thought, action, tool input, and tool output.

## 2. Repository Analysis Agent Refactor

- [x] 2.1 Refactor repository analysis execution flow to use the shared LLM-orchestrated loop instead of direct sequencing.
- [x] 2.2 Route all non-final actions through the existing tool registry and persist outputs in per-step state history.
- [x] 2.3 Preserve final architecture output validation against existing structured schema and renderer integration.
- [x] 2.4 Add/adjust tests for decision parsing, loop progression, final-answer termination, and step logging behavior.

## 3. Cloud Readiness Agent Refactor

- [x] 3.1 Refactor cloud readiness evaluation to run through the LLM action loop for support/version/recommendation steps.
- [x] 3.2 Ensure tool actions are selected dynamically by LLM and invoked through the registry, not hardcoded direct calls.
- [x] 3.3 Preserve deterministic status precedence and final response schema validation.
- [x] 3.4 Add/adjust tests for iterative tool selection, fallback on invalid decisions, and step logging coverage.

## 4. Tech Query Agent Refactor

- [x] 4.1 Refactor tech-query flow so LLM orchestrates intent resolution and policy-tool actions through iterative decisions.
- [x] 4.2 Keep existing deterministic fallback behavior for validation failures and unknown/unsupported edge cases.
- [x] 4.3 Preserve response semantics and endpoint compatibility while moving action selection into the loop.
- [x] 4.4 Add/adjust tests for LLM-driven action dispatch, fallback behavior, and log trace expectations.

## 5. Integration, Regression, and Observability Validation

- [x] 5.1 Verify all three agents still operate through existing orchestrators, endpoints, and MCP tool wiring without contract changes.
- [x] 5.2 Run focused tests for repository analysis, cloud readiness, and tech-query modules and fix regressions.
- [x] 5.3 Run full test suite to confirm no endpoint/pipeline regressions.
- [x] 5.4 Sanity-check console logs across agents to ensure all required per-step fields are consistently emitted.
