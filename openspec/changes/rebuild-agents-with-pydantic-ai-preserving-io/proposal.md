## Why

The rubric requires all agents to be constructed with pydantic-ai, but the current implementation uses custom orchestration loops plus direct OpenAI client calls. This creates a grading gap despite working behavior, so the construction approach must be updated now without changing functional contracts.

## What Changes

- Rebuild agent construction for `RepositoryAnalysisAgent`, `AppCloudReadinessAgent`, and `TechQueryAgent` using pydantic-ai agent primitives.
- Preserve current API-level behavior, payload contracts, and deterministic fallback paths.
- Keep existing input/output schemas unchanged for all agent entry points and orchestrators.
- Remove no-longer-needed custom orchestration code that is replaced by pydantic-ai constructs.
- Add/update tests to verify construction migration did not change functional behavior.

## Capabilities

### New Capabilities
- `pydantic-ai-agent-construction`: Standardize agent construction on pydantic-ai while preserving existing behavior and I/O contracts.

### Modified Capabilities
- `repository-architecture-analysis`: Internal construction path changes to pydantic-ai while preserving output contract and failure semantics.
- `app-cloud-readiness-evaluation`: Internal construction path changes to pydantic-ai while preserving deterministic evaluation plus required summary generation contract.
- `interactive-tech-query-agent`: Internal construction path changes to pydantic-ai while preserving deterministic fallback and response behavior.
- `agent-structured-output-contracts`: Guardrails must be enforced through pydantic-ai construction without changing schema outputs.

## Impact

- Affected code: `app/agents/*.py`, selected orchestrator wiring, and tests under `tests/` for agent/orchestrator behavior.
- Dependencies: add `pydantic-ai` to dependency management.
- APIs: no endpoint request/response shape changes in `app/main.py`.
- Runtime behavior: should remain functionally equivalent except for construction internals and improved rubric alignment.
