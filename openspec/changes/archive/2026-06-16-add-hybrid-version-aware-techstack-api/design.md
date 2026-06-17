## Context

The baseline project already supports GitHub repository and README ingestion, but extraction output is not yet version-aware and not exposed through a team-query endpoint. This change introduces a lightweight hybrid extraction flow combining deterministic regex matching with an LLM fallback, while preserving the current synchronous, minimal architecture.

The change is cross-cutting across constants, extraction logic, API schemas, and the FastAPI endpoint layer. It must remain simple, avoid async/background complexity, and keep clear separation of concerns across modules.

## Goals / Non-Goals

**Goals:**
- Add `app/extraction/` with focused modules: `rule_based.py`, `llm_based.py`, and `hybrid.py`.
- Extract technology names and versions from README content (e.g., Java 17, Spring Boot 2.7, Node.js v18).
- Produce structured output with `name` and optional `version` fields.
- Expose endpoint `GET /techstack?team=<teamname>` returning team-level repository results.
- Keep implementation clean, readable, and extensible without over-engineering.

**Non-Goals:**
- No asynchronous extraction pipelines.
- No queueing/background processing.
- No database persistence.
- No advanced ontology mapping or heavy NLP frameworks.

## Decisions

1. Rule-first hybrid strategy.
- Decision: Run rule-based extraction first and call LLM extraction only when results are empty or too sparse (`<2`).
- Rationale: deterministic extraction is cheaper and easier to debug; fallback increases recall for noisy README formats.
- Alternative considered: always run both extractors; rejected to avoid cost and unnecessary complexity.

2. Canonical keyword list with version regex parsing.
- Decision: Keep canonical technology names in `TECH_KEYWORDS` and use regex scanning around keyword matches to detect version tokens.
- Rationale: preserves simple maintenance and supports version-aware output without schema bloat.
- Alternative considered: storing every version variant in constants; rejected because it is hard to maintain and duplicates parsing logic.

3. Safe LLM JSON parsing with fail-closed behavior.
- Decision: Require strict JSON-array output from LLM and parse defensively; return empty list on parse/shape errors.
- Rationale: protects API stability from malformed model outputs.
- Alternative considered: permissive text parsing; rejected because it introduces brittle heuristics.

4. Merge strategy based on normalized technology name.
- Decision: deduplicate by normalized name and prefer entries that contain a version over entries without version.
- Rationale: provides stable output quality and predictable conflict handling.
- Alternative considered: keep all duplicates; rejected due to noisy API responses.

5. Keep endpoint orchestration in `main.py` and extraction concerns in `app/extraction/`.
- Decision: endpoint handles flow orchestration only (GitHub fetch -> extract -> shape response).
- Rationale: keeps separation of concerns and future testability.
- Alternative considered: embedding extraction in GitHub service; rejected to avoid coupling ingestion with extraction logic.

## Risks / Trade-offs

- [Rule-based parser may miss uncommon phrasing] -> Mitigation: fallback to LLM when extraction confidence is low (few matches).
- [LLM may return invalid JSON] -> Mitigation: strict parse + graceful fallback to empty list.
- [Version detection may capture false positives] -> Mitigation: constrain regex around known technology matches and normalize outputs.
- [Increased latency when fallback is used] -> Mitigation: run fallback conditionally only when rule-based output is sparse.

## Migration Plan

1. Add extraction module files under `app/extraction/`.
2. Expand keyword constants and update schema models for version-aware items.
3. Add team query endpoint and wire extraction flow.
4. Smoke test endpoint against sample repos and validate response shape.

No rollback complexity beyond reverting these module changes.

## Open Questions

- Should fallback threshold remain fixed at `<2` or become configurable in settings?
- Should future iterations add confidence scores per extracted technology?
