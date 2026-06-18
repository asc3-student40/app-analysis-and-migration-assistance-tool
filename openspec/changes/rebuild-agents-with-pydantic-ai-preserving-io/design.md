## Context

The current agent layer uses custom orchestration (`LLMToolExecutionLoop`) and direct OpenAI client calls inside each agent class. This works functionally, but rubric criteria require agent construction with pydantic-ai. The migration must keep endpoint behavior stable and preserve all existing typed contracts in `app/models/schema.py`.

Constraints:
- No API contract changes in `app/main.py`.
- Keep deterministic fallbacks and failure semantics already covered by tests.
- Keep output files and payload shapes unchanged.
- Minimize file churn; remove only code made obsolete by the migration.

## Goals / Non-Goals

**Goals:**
- Construct all three agents (`RepositoryAnalysisAgent`, `AppCloudReadinessAgent`, `TechQueryAgent`) using pydantic-ai.
- Preserve existing inputs/outputs, schema validation, and retry/fallback behavior.
- Keep tool-registry-driven evaluation logic and deterministic behavior intact.
- Keep tests green with focused updates where construction internals change.

**Non-Goals:**
- No new endpoint features or UI behavior changes.
- No output schema redesign.
- No policy decision logic rewrite.

## Decisions

### Decision 1: Introduce a shared pydantic-ai construction wrapper for agent execution
- Use `pydantic_ai.Agent` as the construction primitive for each agent flow.
- Keep existing prompts, tool intents, and structured output models.
- Rationale: satisfies rubric while avoiding broad behavior drift.
- Alternative considered: only add dependency and keep custom loop. Rejected because it does not meet the requirement that agents be constructed with pydantic-ai.

### Decision 2: Preserve existing model contracts by mapping pydantic-ai outputs back into current schemas
- Continue validating final outputs through existing Pydantic schemas (`ArchitectureDoc`, `CloudReadinessSummary`, etc.).
- Rationale: protects endpoint compatibility and existing tests.
- Alternative considered: replace existing schemas with pydantic-ai-native output models everywhere. Rejected to avoid unnecessary contract churn.

### Decision 3: Migrate incrementally per agent and keep deterministic fallback paths unchanged
- Refactor one agent at a time while retaining fallback/error pathways and request logging semantics.
- Rationale: lowers regression risk and keeps troubleshooting scoped.
- Alternative considered: full rewrite from scratch in one pass. Rejected due to higher breakage risk.

### Decision 4: Remove obsolete orchestration utilities only after migration completion
- Decommission or reduce `LLMToolExecutionLoop` only when no longer used.
- Rationale: avoid dead code while preserving rollback safety during implementation.
- Alternative considered: immediate deletion. Rejected because it complicates staged verification.

## Risks / Trade-offs

- [Risk] pydantic-ai runtime behavior differs from custom orchestration semantics (tool retries/decision loops) -> Mitigation: lock behavior with targeted agent tests and explicit fallback assertions.
- [Risk] Hidden output formatting changes in summary or parse paths -> Mitigation: retain existing schema validation plus golden-behavior tests for deterministic cases.
- [Risk] Dependency/version conflicts when adding pydantic-ai -> Mitigation: pin compatible versions and run full test suite.
- [Risk] Over-refactor introduces unnecessary file churn -> Mitigation: limit edits to agent construction surfaces and remove only clearly unused files/functions.

## Migration Plan

1. Add `pydantic-ai` dependency and any required compatible pins.
2. Implement shared construction helpers for pydantic-ai agent setup.
3. Refactor `RepositoryAnalysisAgent` construction/execution to pydantic-ai while preserving return types and errors.
4. Refactor `AppCloudReadinessAgent` and keep deterministic evaluation + required summary behavior unchanged.
5. Refactor `TechQueryAgent` construction to pydantic-ai with deterministic fallback unchanged.
6. Remove or slim obsolete orchestration code that is no longer referenced.
7. Update and run targeted tests, then full suite.

## Open Questions

- Should pydantic-ai model configuration be centralized in `app/config.py` as an explicit provider abstraction, or remain local to agent modules?
- Do we preserve existing trace log message text exactly, or allow equivalent semantics with updated wording?
