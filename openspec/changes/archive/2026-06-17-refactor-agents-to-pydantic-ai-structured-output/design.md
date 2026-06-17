## Context

The repository currently has two LLM-assisted agents with different output styles:
- repository architecture analysis generates free-form Markdown directly from LLM output
- app cloud-readiness combines deterministic tool evaluation with a free-text summary

This inconsistency reduces validation guarantees and makes cross-agent composition harder, especially for the combined `/assessment/{team_name}` flow. The change introduces a Pydantic-first contract so both agents emit validated structures, while preserving existing tool registry, MCP tooling, and extraction behavior.

## Goals / Non-Goals

**Goals:**
- Define shared output contracts in `app/models/schema.py` for architecture and cloud-readiness results.
- Ensure LLM outputs are validated before returning from agents.
- Keep deterministic readiness classification logic intact while structuring summary reasoning.
- Move Markdown formatting responsibilities outside agents into dedicated rendering utilities.
- Provide one retry for structured-output validation failures.

**Non-Goals:**
- Replacing MCP server/tool registry architecture.
- Changing GitHub extraction or policy evaluation tool logic.
- Introducing new external frameworks beyond currently used libraries.
- Redesigning existing endpoint routes.

## Decisions

1. **Use unified Pydantic schemas as the canonical contract**
- Decision: Add `ArchitectureDoc`, `TechEvaluation`, `RepoEvaluation`, `CloudReadinessSummary`, and `AppCloudReadinessResponse` to `app/models/schema.py`.
- Rationale: A single typed contract allows agents, orchestrators, and endpoints to share validated structures and prevents schema drift.
- Alternative considered: Keep ad-hoc dictionaries and validate manually. Rejected due to weaker type safety and repeated validation code.

2. **Repository analysis agent returns structured data, not final markdown**
- Decision: Change repository analysis generation to produce `ArchitectureDoc`; render markdown in `render_architecture_markdown(ArchitectureDoc)`.
- Rationale: Separating content generation from presentation enables deterministic section ordering, prevents duplicate sections, and makes output reusable.
- Alternative considered: Keep markdown generation in-agent and post-parse fields. Rejected due to brittle parsing and inconsistent section extraction.

3. **Cloud readiness keeps deterministic evaluation path, but summary is structured**
- Decision: Preserve existing tool-based per-tech evaluation and overall status aggregation; replace free-text summary with validated `CloudReadinessSummary` generation.
- Rationale: Maintains deterministic correctness while improving reasoning clarity and downstream interoperability.
- Alternative considered: Make full readiness evaluation LLM-driven. Rejected because it weakens deterministic policy compliance.

4. **Validation-and-retry strategy for LLM outputs**
- Decision: Validate LLM result against target schema and retry once with the same payload when validation fails, then fallback to deterministic summary logic where applicable.
- Rationale: Improves robustness with minimal complexity.
- Alternative considered: unlimited retries or no retries. Rejected due to either operational unpredictability or poor resilience.

5. **Status normalization for per-tech readiness output**
- Decision: Use `PASS`, `UPGRADE_REQUIRED`, `UNSUPPORTED`, `UNKNOWN` in `TechEvaluation`; map `UNSUPPORTED` to app-level `NOT_READY` precedence.
- Rationale: Aligns status naming with user-facing semantics while keeping overall precedence deterministic.
- Alternative considered: keep `REWRITE_REQUIRED`. Rejected for lower readability and weaker interoperability with downstream consumers.

## Risks / Trade-offs

- **[Risk] Response shape breaking change for cloud readiness consumers** → Mitigation: Document change in proposal/specs and update orchestrator/API tests for new nested summary object.
- **[Risk] LLM structured output still returns malformed payloads** → Mitigation: enforce schema validation + one retry + deterministic fallback.
- **[Risk] Markdown content drift after moving rendering outside agent** → Mitigation: central renderer utility with explicit section mapping and renderer-focused tests.
- **[Trade-off] Slightly more model classes and conversion code** → Mitigation: keep model set small and directly aligned with endpoint payloads.

## Migration Plan

1. Add unified schemas in `app/models/schema.py`.
2. Refactor repository analysis agent to output `ArchitectureDoc` and add markdown renderer utility.
3. Refactor cloud-readiness summary generation to output `CloudReadinessSummary` and wrap final payload in `AppCloudReadinessResponse`.
4. Update orchestrators and API serialization to consume model-based outputs without changing route paths.
5. Update tests for model validation, summary shaping, markdown rendering, and endpoint payload compatibility.
6. Rollback strategy: retain previous summary/markdown generation code behind straightforward git revert if integration issues appear.

## Open Questions

- Should `/app-cloud-readiness/{team_name}` expose both legacy flat fields and the new nested summary during a short compatibility window, or switch immediately to the new schema?
- Should renderer utilities live in `app/tools/` or a dedicated `app/rendering/` module for long-term maintainability?