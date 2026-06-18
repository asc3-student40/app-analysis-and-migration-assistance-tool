# Agent Behavioral Guidelines - App Analysis and Migration Assistance Tool

These instructions apply to autonomous agent work in this repository.

## Project Scope
- This is a FastAPI application for repository architecture analysis, cloud readiness evaluation, and natural-language tech policy guidance.
- Primary API endpoints:
  - GET /
  - GET /techstack
  - GET /analyze/{team_name}
  - GET /tech-query
  - GET /app-cloud-readiness/{team_name}
  - GET /assessment/{team_name}
- Core agent modules are under app/agents and orchestrators are under app/pipeline.

## Core Agent Responsibilities
- RepositoryAnalysisAgent:
  - Produces a validated ArchitectureDoc payload from tech stack plus markdown docs.
  - Uses pydantic-ai construction for synthesis and a guarded LLM tool-execution loop for orchestration decisions.
  - Must fail clearly when required synthesis output is missing or invalid.
- AppCloudReadinessAgent:
  - Performs deterministic per-technology evaluation against policy.
  - Uses pydantic-ai construction for required LLM summary generation and validates summary output against schema.
  - Must fail clearly when summary generation cannot be produced as model-valid output after retry.
- TechQueryAgent:
  - Supports deterministic baseline behavior and optional LLM-orchestrated flow.
  - Uses pydantic-ai construction for LLM parse/orchestration paths.
  - Uses deterministic multi-technology comparison for disjunctive queries (for example, "A or B", "A vs B") to avoid unstable single-entity collapse.
  - Must always fall back safely to deterministic behavior on orchestration failures.

## MCP and Tooling Expectations
- Local MCP server is defined in app/mcp/server.py.
- Tool names and tool arguments must remain stable unless corresponding tests and callers are updated.
- Tool functions should keep clear docstrings and predictable argument names to improve reliable tool selection.
- handle_command contract:
  - action=list_tools returns registered tools.
  - action=call_tool requires valid name and object arguments.

## Data and Model Contracts
- Pydantic contracts in app/models/schema.py are source of truth for structured outputs.
- Do not bypass model validation in agent finalization paths.
- Changes to output shape must include matching updates to tests and user stories.

## Logging and Observability
- Runtime logs are managed by app/logging/runtime_logger.py.
- Preserve request_id propagation and agent-step trace visibility.
- Do not remove startup/shutdown log lifecycle hooks from app main lifespan unless explicitly requested.

## Safety and Change Boundaries
- Treat app/mock_data as fixture data; do not change it unless the task explicitly requires fixture updates.
- Avoid destructive git operations.
- Do not remove tests to make the suite pass.
- Keep fixes minimal and scoped to the requested behavior.

## Testing Requirements
- For local verification run:
  - .venv\Scripts\python.exe -m pytest
- For coverage checks run:
  - .venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing
- For ITC.003 execution records run:
  - pytest tests/ -v --tb=short --junitxml=docs/test-results.xml
- Any change in agents, orchestrators, tool registry, or endpoint behavior must include or update tests in tests/.
- Prefer deterministic tests; when testing deterministic tech-query behavior, force OPENAI_API_KEY empty in test scope.

## OpenSpec Alignment
- Keep implementation consistent with specs under openspec/specs and active changes under openspec/changes.
- If behavior intentionally diverges from existing specs, update specs and tasks in the same workstream.

## Definition of Done
- Targeted tests pass and full suite is green.
- No regression in endpoint contracts.
- Outputs remain model-valid for architecture and cloud-readiness flows.
- User-facing stories in user-stories.md stay aligned with implemented behavior.
