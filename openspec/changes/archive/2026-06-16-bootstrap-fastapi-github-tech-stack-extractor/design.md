## Context

This change introduces a first implementation baseline for a GitHub tech stack extractor service. The current workspace had no existing application code and no baseline specs. The system must stay intentionally minimal while establishing clear module boundaries so future enhancements (more providers, better extraction, persistence, or async processing) can be added without rewriting core structure.

Key constraints:
- Keep implementation simple and readable.
- Use synchronous request flow for now.
- No database layer.
- Configure secrets via environment variables.

## Goals / Non-Goals

**Goals:**
- Provide a modular FastAPI project skeleton under `app/`.
- Implement a reusable GitHub API client with token auth, basic pagination, and minimal error handling.
- Implement service functions that gather repos and README data with clean structures.
- Define clear Pydantic schemas for tech stack responses.
- Provide a shared technology keyword list for extraction-oriented workflows.

**Non-Goals:**
- No asynchronous networking or background jobs.
- No persistence/database integration.
- No production-grade retry orchestration or distributed rate-limit management.
- No full NLP/LLM extraction pipeline in this phase.

## Decisions

1. Synchronous architecture with FastAPI and `requests`.
- Rationale: matches current requirement for simplicity and avoids async complexity.
- Alternative considered: async HTTP client (`httpx` + async endpoints), rejected for initial version to reduce moving parts.

2. Layered module separation (`client.py` and `service.py`).
- Rationale: isolates external API mechanics from business flow and response shaping.
- Alternative considered: single module for all GitHub logic, rejected because it would reduce extensibility.

3. Environment configuration centralized in `config.py` using `python-dotenv`.
- Rationale: makes local setup straightforward and avoids scattering env lookups.
- Alternative considered: direct `os.getenv` calls across modules, rejected due to weaker maintainability.

4. Capability-first OpenSpec structure with one spec per capability from proposal.
- Rationale: keeps requirements traceable and maps directly to implementation scope.
- Alternative considered: one large merged spec file, rejected due to poorer change isolation.

5. Minimal error handling and pagination in the GitHub client.
- Rationale: enough reliability for a first usable baseline while keeping code concise.
- Alternative considered: comprehensive retry/backoff and advanced pagination controls, deferred to a future hardening change.

## Risks / Trade-offs

- [GitHub API rate limits may interrupt large org scans] -> Mitigation: surface clear errors and keep pagination logic bounded; add rate-limit strategy in a later change.
- [README retrieval can fail for some repositories] -> Mitigation: return structured partial results and continue processing remaining repositories.
- [Keyword list may produce incomplete or noisy stack extraction] -> Mitigation: treat list as configurable constant and iterate over time.
- [Token misconfiguration blocks API usage] -> Mitigation: centralize config and fail fast with explicit error messages where practical.
