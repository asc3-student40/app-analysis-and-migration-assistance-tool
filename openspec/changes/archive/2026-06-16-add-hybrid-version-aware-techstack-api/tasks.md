## 1. Extraction Module Setup

- [x] 1.1 Create `app/extraction/` with `__init__.py`, `rule_based.py`, `llm_based.py`, and `hybrid.py`.
- [x] 1.2 Add or verify extraction dependencies and configuration usage needed for OpenAI-based fallback.

## 2. Keywords and Rule-Based Extraction

- [x] 2.1 Expand `app/constants/tech_keywords.py` with canonical frontend/backend/cloud/tooling names including Java ecosystem entries.
- [x] 2.2 Implement README section targeting in `rule_based.py` for headings like `Tech Stack` and `Built With`.
- [x] 2.3 Implement regex-based version capture for patterns such as `Spring Boot 2.7`, `Java 17`, `Node.js v18`, and `Python 3.10`.
- [x] 2.4 Return normalized rule-based output as list of `{name, version}` objects with `version = null` when missing.

## 3. LLM and Hybrid Extraction

- [x] 3.1 Implement `llm_based.py` prompt flow using OpenAI API with strict JSON-array output contract.
- [x] 3.2 Add safe parsing in `llm_based.py` to gracefully handle invalid JSON and return an empty list on failure.
- [x] 3.3 Implement `hybrid.py` to run rule-based extraction first and trigger LLM fallback when result count is below threshold.
- [x] 3.4 Merge and deduplicate hybrid results by technology name, preferring entries with version information.

## 4. Schema and API Integration

- [x] 4.1 Update `app/models/schema.py` with `TechItem` and version-aware `RepoTechStack` types.
- [x] 4.2 Update `app/main.py` to add `GET /techstack?team=<teamname>` endpoint.
- [x] 4.3 Wire endpoint flow: fetch repos/readmes via GitHub service, run hybrid extraction per repo, and build structured team response.

## 5. Validation and Cleanliness

- [x] 5.1 Validate endpoint response shape: `{ team, results: [{ repo_name, tech_stack: [{name, version}] }] }`.
- [x] 5.2 Verify module boundaries preserve separation of concerns between GitHub ingestion, extraction, and API layers.
- [x] 5.3 Perform smoke checks on mixed structured/unstructured README samples and keep code minimal/readable.

## 6. Input Robustness Adjustment

- [x] 6.1 Support org-level and team-slug-level inputs in `/techstack` query parameters.
- [x] 6.2 Add team-specific GitHub ingestion service/client path (`org + team slug`) while preserving org behavior.
- [x] 6.3 Improve 502 guidance message with explicit valid input patterns.
