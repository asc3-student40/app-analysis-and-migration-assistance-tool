## Context

The project already adopted structured outputs for repository analysis and cloud readiness, but other LLM-assisted paths still parse raw text/JSON manually. The highest-fragility areas are LLM-based technology extraction and natural-language tech-query interpretation, where malformed model output can degrade quality or require repetitive parsing logic.

## Goals / Non-Goals

**Goals:**
- Add Pydantic AI where it provides clear reliability gains in existing LLM-assisted paths.
- Keep deterministic policy evaluation and rule-based extraction logic unchanged.
- Reuse existing schema patterns and add only minimal new model structures as needed.
- Add one-retry validation/fallback behavior to avoid fragile output parsing.

**Non-Goals:**
- Rewriting all agents to full generative flows.
- Introducing new frameworks, transport layers, or API route changes.
- Changing MCP tool registry architecture.
- Replacing deterministic support/version decision logic.

## Decisions

1. **Target only two necessary paths first**
- Decision: apply Pydantic AI to `app/extraction/llm_based.py` and tech-query parse intent/entity extraction in `app/agents/tech_query_agent.py`.
- Rationale: these are currently LLM/text-parsing heavy and benefit most from schema validation with minimal blast radius.
- Alternative: broad project-wide rewrite. Rejected as over-engineering for current scope.

2. **Preserve deterministic decision core in tech-query**
- Decision: use Pydantic AI only to structure parse output (intent/tech/version/list intent), then continue using existing tool-registry evaluation.
- Rationale: keeps policy outcomes deterministic while improving resilience of query understanding.
- Alternative: let LLM produce final recommendation text. Rejected to avoid policy drift and inconsistent outputs.

3. **Add retry-on-validation-failure once**
- Decision: for each new Pydantic AI parse/extract step, retry once when schema validation fails, then fallback to existing safe behavior.
- Rationale: improves robustness without complex retry policies.
- Alternative: unlimited retries. Rejected due to latency/cost unpredictability.

4. **Keep schema additions minimal**
- Decision: introduce only tiny parse/extraction models required for these flows; reuse existing `TechItem`-compatible structures where possible.
- Rationale: avoid model sprawl and maintenance overhead.
- Alternative: add broad generic schema hierarchy. Rejected as unnecessary complexity.

## Risks / Trade-offs

- **[Risk] Query interpretation regressions in edge phrasing** → Mitigation: keep current regex fallback path and expand tests for ambiguous inputs.
- **[Risk] LLM extraction may still return malformed payloads** → Mitigation: strict schema validation + single retry + current empty-list fallback.
- **[Trade-off] Additional model/parsing layers** → Mitigation: scope to the two highest-value paths only.

## Migration Plan

1. Add minimal schema models required for extraction/tech-query parse payloads (if existing models are insufficient).
2. Refactor `llm_based.py` to validate structured extraction output via Pydantic AI.
3. Refactor `TechQueryAgent` query parsing path to use schema-validated Pydantic AI parse output with deterministic fallback.
4. Update tests for extraction + tech-query parse success/failure/retry behavior.
5. Run full tests and confirm no route or MCP behavior changes.

## Open Questions

- Should tech-query structured parse be enabled for every request or only for low-confidence regex cases?
- Should extraction fallback threshold behavior remain unchanged when Pydantic AI returns partially valid outputs?