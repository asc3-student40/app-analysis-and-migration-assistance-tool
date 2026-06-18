## 1. Shared Structured LLM Execution Foundation

- [x] 1.1 Add or update shared Pydantic decision/output models for `AgentDecision`, `ArchitectureDoc`, `AppCloudReadiness`, and `TechQueryResponse` usage boundaries
- [x] 1.2 Refactor shared LLM execution helpers to request schema-constrained outputs and remove manual JSON parsing paths where applicable
- [x] 1.3 Implement one-retry validation policy for decision and final-output schema validation failures

## 2. Guardrails and Safe Execution Controls

- [x] 2.1 Add per-agent max-step enforcement for LLM/tool reasoning loops
- [x] 2.2 Enforce allowed actions as known tool names plus `final_answer` for each agent context
- [x] 2.3 Add tool-input validation prior to dispatch and safe retry/termination behavior for invalid actions or malformed input

## 3. Agent Refactors With Behavior Parity

- [x] 3.1 Refactor `RepositoryAnalysisAgent` LLM decision/finalization flow to Pydantic-validated execution without changing outputs
- [x] 3.2 Refactor `AppCloudReadinessAgent` optional LLM summary generation to schema-constrained output with deterministic fallback parity
- [x] 3.3 Refactor `TechQueryAgent` structured parse/orchestration flow to Pydantic-validated decisions while preserving deterministic baseline and fallback behavior

## 4. Observability and Prompt Hardening

- [x] 4.1 Add structured step logging for step number, thought, action, input, tool output, retry events, and termination reason
- [x] 4.2 Update relevant LLM prompts to require strict schema-conformant JSON output with no extra prose
- [x] 4.3 Ensure logging additions do not alter API responses or existing rendered outputs

## 5. Verification and Regression Safety

- [x] 5.1 Add/update unit tests for schema validation retries, invalid action handling, input validation, and step-limit termination
- [x] 5.2 Add/update regression tests to confirm repository analysis, cloud readiness, and tech query outputs remain behaviorally equivalent
- [x] 5.3 Run test suite and coverage checks (`.venv\Scripts\python.exe -m pytest` and `.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing`) and document any parity deltas before apply
