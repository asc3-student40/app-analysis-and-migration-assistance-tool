## Why

The project needs a clean starting architecture to extract likely technologies used by GitHub repositories from README content without over-engineering. Establishing a modular FastAPI foundation now allows rapid iteration while keeping integration points clear for later enhancements.

## What Changes

- Create a minimal but extensible Python FastAPI project structure under `app/` with clear module boundaries.
- Add centralized environment configuration using `python-dotenv` for `GITHUB_TOKEN` and `OPENAI_API_KEY`.
- Implement a reusable GitHub API client using `requests` with token authentication, basic pagination handling, and error handling.
- Add service-layer functions to collect repositories for a team or organization and fetch README content with clean structured outputs.
- Define Pydantic response schemas for repository tech-stack extraction outputs.
- Add a shared technology keyword catalog for simple extraction logic inputs.
- Initialize the FastAPI application with a placeholder endpoint and no database, async flows, or unnecessary abstractions.

## Capabilities

### New Capabilities
- `fastapi-project-bootstrap`: Establishes the base modular FastAPI project structure and application entrypoint.
- `github-repository-readme-ingestion`: Enables retrieval of repositories and README content from a GitHub team or organization.
- `tech-stack-schema-and-keywords`: Defines response schemas and shared technology keyword constants used for extraction output.

### Modified Capabilities

## Impact

- Affected code: New modules in `app/main.py`, `app/config.py`, `app/github/client.py`, `app/github/service.py`, `app/models/schema.py`, and `app/constants/tech_keywords.py`.
- APIs: Introduces a placeholder FastAPI endpoint and internal service interfaces for GitHub ingestion.
- Dependencies: Adds `fastapi`, `pydantic`, `requests`, and `python-dotenv` as core runtime dependencies.
- Systems: Outbound calls to GitHub REST API using token-based authentication.
