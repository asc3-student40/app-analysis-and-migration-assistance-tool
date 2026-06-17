## 1. Minimal Schema and Dependency Alignment

- [x] 1.1 Review existing models in `app/models/schema.py` and add only the minimal additional schema(s) needed for LLM extraction/tech-query parse payload validation.
- [x] 1.2 Confirm `requirements.txt` includes only required packages for Pydantic AI usage and avoid introducing extra dependencies.

## 2. LLM Tech Extraction Hardening

- [x] 2.1 Refactor `app/extraction/llm_based.py` to validate LLM extraction output using structured schema validation instead of ad-hoc `json.loads` item checks.
- [x] 2.2 Add one-retry behavior for schema validation failures and preserve current safe fallback (empty list) after retry failure.
- [x] 2.3 Add/update extraction tests for valid structured output, malformed payload retry, and fallback behavior.

## 3. Tech Query Structured Parsing (Minimal Scope)

- [x] 3.1 Add a minimal structured parse path in `app/agents/tech_query_agent.py` for intent + entities (tech/version/list intent), keeping deterministic evaluation logic unchanged.
- [x] 3.2 Implement one-retry validation behavior for structured parse and fallback to current deterministic parse on repeated failure.
- [x] 3.3 Add/update tech-query tests to cover structured parse success, retry path, and fallback path without changing final recommendation semantics.

## 4. Integration and Regression Validation

- [x] 4.1 Update orchestrator wiring only where required (if any) while preserving endpoint routes and MCP tool behavior.
- [x] 4.2 Run focused tests for extraction + tech-query modules and verify no regressions in existing endpoints.
- [x] 4.3 Run full test suite and verify everything remains green.