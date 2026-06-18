# Copilot Instructions - App Analysis and Migration Assistance Tool

## Purpose
- This repository provides a FastAPI service for:
    - GitHub README ingestion and tech stack extraction
    - Repository architecture analysis
    - Cloud-readiness evaluation against policy
    - Natural-language tech policy query responses
    - Parallel combined assessment via local MCP tool calls

## Runtime and Stack
- Python 3.12 in the local virtual environment.
- FastAPI for API endpoints.
- Pydantic v2 models in app/models/schema.py for typed contracts.
- OpenAI integration for required repository analysis synthesis and required cloud-readiness summary generation; optional for tech-query orchestration path.

## API Surface (Source of Truth)
- Keep endpoint behavior aligned with app/main.py:
    - GET /
    - GET /techstack
    - GET /analyze/{team_name:path}
    - GET /tech-query
    - GET /app-cloud-readiness/{team_name:path}
    - GET /assessment/{team_name:path}

## Agent and Orchestrator Conventions
- Repository analysis:
    - Validate synthesized payloads through ArchitectureDoc before rendering.
    - Persist markdown outputs to output/{app_name}_architecture.md.
- Cloud readiness:
    - Keep per-tech evaluation deterministic against policy.
    - Use LLM as required summary generation stage with schema validation and retry.
    - Fail clearly if summary generation cannot produce model-valid output.
- Tech query:
    - Preserve deterministic fallback as baseline behavior.
    - Keep deterministic multi-technology comparison for disjunctive prompts (for example, "A or B" / "A vs B") so output remains stable.
    - LLM parse/orchestration paths must fail safe and return deterministic output when needed.

## MCP and Tool Contracts
- Local MCP server is app/mcp/server.py.
- Do not change tool names or argument contracts without updating callers and tests.
- Tool descriptions/docstrings should be clear and action-oriented so selection remains reliable.
- Maintain behavior for list_tools and call_tool command handling.

## Data Contracts
- Treat Pydantic schemas in app/models/schema.py as authoritative contracts.
- Do not bypass model_validate/model_dump checks in agent finalization paths.
- If output shapes change, update tests and user-stories.md in the same change.

## Logging and Diagnostics
- Runtime logging lifecycle lives in app/logging/runtime_logger.py.
- Preserve request_id propagation and agent step logs.
- Keep logs useful for diagnosing endpoint failures and orchestration paths.

## Test Expectations
- Fast checks:
    - .venv\Scripts\python.exe -m pytest
- Coverage checks:
    - .venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing
- For deterministic tech-query tests, force OPENAI_API_KEY empty in test scope unless the test explicitly targets LLM behavior.
- Do not remove tests to make failures disappear; fix behavior or test assumptions.

## Change Discipline
- Keep edits scoped and minimal.
- Avoid modifying app/mock_data fixtures unless the task explicitly asks for fixture updates.
- Align implementation with OpenSpec artifacts under openspec/.
- Keep AGENTS.md and user-stories.md consistent with current implementation.

## RAPID DevSecOps Conventions

### ITC.014 — Requirements Traceability
Every commit message must reference the applicable user story from `user-stories.md`.

Format: `[US-XXX] Short description of change`
Example: `[US-001] Implement check_budget with overage detection`

A commit that touches multiple stories may reference both: `[US-001][US-005] Add budget overage to rationale`

### ITC.003 — Test Execution Records
Run the test suite with results capture before every code review and Go/No-Go:

```
pytest tests/ -v --tb=short --junitxml=docs/test-results.xml
```

Commit `docs/test-results.xml` alongside the code under review. This file is the
ITC.003-compliant test execution record.

### ITC.013 — Backout Plan
`backoutPlan.md` at the repository root is a living document. Update it:
- Before the Session 4 peer review (fill in stable baseline commit hash and contacts)
- Whenever the revert procedure or deployment approach changes

