## Why

Some LLM-assisted flows still rely on free-form text parsing and manual JSON normalization, which creates avoidable fragility and inconsistent validation guarantees. A focused Pydantic AI expansion is needed now to improve reliability while avoiding over-engineering.

## What Changes

- Apply Pydantic AI structured output to LLM-based tech extraction so output is validated by schema instead of ad-hoc JSON parsing.
- Add a minimal structured parse step for interactive tech-query understanding (intent + entities) where it improves robustness, while retaining deterministic policy/tool evaluation.
- Reuse existing schema contracts and add only the smallest additional models needed for these flows.
- Add one-retry validation behavior in new Pydantic AI steps and preserve deterministic fallbacks.
- Keep MCP tools, orchestration patterns, and existing endpoint routes unchanged.

## Capabilities

### New Capabilities
- None.

### Modified Capabilities
- `hybrid-version-aware-tech-extraction`: LLM extraction path moves to schema-validated Pydantic AI output with minimal fallback logic.
- `interactive-tech-query-agent`: query interpretation gains minimal Pydantic AI structured parsing while keeping current deterministic policy checks.
- `agent-structured-output-contracts`: extend shared structured-output contract usage to these additional LLM-assisted application paths.

## Impact

- Affected code:
  - `app/extraction/llm_based.py`
  - `app/agents/tech_query_agent.py`
  - `app/pipeline/tech_query_orchestrator.py` (if parser wiring changes)
  - `app/models/schema.py` (small additions only if required)
  - relevant unit tests for extraction and tech-query behavior
- APIs and routes:
  - No endpoint route additions/removals.
  - Existing response behavior remains stable except for improved parsing robustness.
- Dependencies:
  - Reuse existing OpenAI dependency and Pydantic stack; no new framework introduction.