## 1. Dependency and Construction Setup

- [x] 1.1 Add `pydantic-ai` to dependencies with compatible version constraints and verify environment install succeeds.
- [x] 1.2 Add a shared pydantic-ai construction/helper module for agent initialization, model binding, and structured result handling.
- [x] 1.3 Keep existing schema models as source-of-truth contracts and define adapter utilities so pydantic-ai outputs map to current Pydantic schemas.

## 2. Repository Analysis Agent Migration

- [x] 2.1 Refactor `RepositoryAnalysisAgent` construction and execution path to use pydantic-ai primitives instead of direct custom orchestration.
- [x] 2.2 Preserve current architecture synthesis prompts, retry semantics, and clear failure behavior for missing/invalid structured outputs.
- [x] 2.3 Validate that returned payload remains compatible with `ArchitectureDoc` and downstream markdown rendering unchanged.

## 3. Cloud Readiness Agent Migration

- [x] 3.1 Refactor `AppCloudReadinessAgent` LLM-assisted stages to use pydantic-ai construction while keeping deterministic per-tech evaluation unchanged.
- [x] 3.2 Preserve required summary generation contract and ensure normalized summary still validates against `CloudReadinessSummary`.
- [x] 3.3 Preserve current escalation/failure semantics when summary generation cannot produce model-valid output.

## 4. Tech Query Agent Migration

- [x] 4.1 Refactor `TechQueryAgent` LLM parse/orchestration construction to pydantic-ai while preserving deterministic baseline behavior.
- [x] 4.2 Preserve deterministic disjunctive multi-technology handling (`A or B`, `A vs B`) and stable response semantics.
- [x] 4.3 Keep safe fallback behavior for missing key, parse failures, and orchestration failures.

## 5. Cleanup and Compatibility Safeguards

- [x] 5.1 Remove or reduce obsolete non-pydantic-ai orchestration code that is no longer referenced after migration.
- [x] 5.2 Ensure no endpoint request/response contract changes in `app/main.py` and orchestrator outputs.
- [x] 5.3 Avoid adding unnecessary files and keep changes scoped to agent construction migration.

## 6. Validation and Regression Testing

- [x] 6.1 Update/add targeted unit tests for all three agents to assert pydantic-ai construction paths and unchanged output contracts.
- [x] 6.2 Update/add orchestrator and endpoint regression tests to ensure behavior/input/output parity is preserved.
- [x] 6.3 Run full test suite and coverage checks; resolve regressions without weakening tests.
