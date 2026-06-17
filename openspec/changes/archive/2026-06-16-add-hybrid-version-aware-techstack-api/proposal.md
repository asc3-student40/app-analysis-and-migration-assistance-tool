## Why

The current service can fetch repositories and README content but does not produce version-aware technology extraction through a team-driven API response. Adding a simple hybrid extractor now improves practical output quality while keeping the architecture clean and extensible.

## What Changes

- Add a new extraction module under `app/extraction/` with:
  - `rule_based.py` for markdown-aware, regex-assisted technology/version extraction
  - `llm_based.py` for OpenAI-assisted extraction with strict JSON output parsing
  - `hybrid.py` to orchestrate fallback and deduplicated merge behavior
- Expand and normalize `TECH_KEYWORDS` coverage to support broader backend/frontend ecosystems, including Java and Spring tooling.
- Update schema models to include structured technology items with optional versions.
- Add a new API endpoint `GET /techstack?team=<teamname>` that:
  - fetches repos and README content via GitHub service
  - runs hybrid extraction per repository
  - returns structured team-level results
- Keep implementation synchronous, minimal, and modular with clear separation between GitHub, extraction, and API layers.

## Capabilities

### New Capabilities
- `hybrid-version-aware-tech-extraction`: Adds rule-based + LLM fallback extraction that returns canonical technology names with optional versions.

### Modified Capabilities
- `github-repository-readme-ingestion`: Integrates ingestion flow with extraction-ready README processing per repository for team-level API responses.
- `tech-stack-schema-and-keywords`: Upgrades keyword coverage and response schema shape to include version-aware technology objects.
- `fastapi-project-bootstrap`: Extends API surface with a team-query endpoint for repository tech stack results.

## Impact

- Affected code: `app/extraction/rule_based.py`, `app/extraction/llm_based.py`, `app/extraction/hybrid.py`, `app/constants/tech_keywords.py`, `app/models/schema.py`, `app/main.py`.
- APIs: Adds `GET /techstack?team=<teamname>` endpoint and structured response payload with `name` and `version` fields.
- Dependencies: Uses existing OpenAI and HTTP client capabilities; no new framework required.
- Systems: Increases extraction processing complexity modestly while preserving current synchronous architecture.
