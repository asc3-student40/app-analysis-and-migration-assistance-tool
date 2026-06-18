# App Analysis and Migration Assistance Tool

## Scenario

This project is a FastAPI-based analysis assistant for cloud migration planning. It ingests
repository README content, extracts technology stacks, generates architecture analysis, evaluates
cloud readiness against policy, and answers natural-language technology policy questions.

The app supports both deterministic and LLM-assisted agent flows. Deterministic policy comparison
remains the baseline source of truth for per-technology readiness decisions and tech-query fallback
behavior. Agent construction uses pydantic-ai primitives while preserving current endpoint
contracts and typed schema boundaries. LLM paths are used for repository architecture synthesis
and cloud-readiness summary generation with typed Pydantic validation and guarded retries. For
disjunctive multi-technology
queries (for example, "A or B for cloud?"), tech-query applies a deterministic comparison guardrail
to produce stable outputs even when LLM orchestration is enabled.

The app also ships a dashboard UI entry route and static artifact serving for UI-first demos:

- `GET /dashboard`
- `GET /dashboard/mock-results`
- `/dashboard-assets/*`
- `/dashboard-output/*`

## Acceptance Criteria

- [ ] API starts successfully and root health endpoint returns status plus active runtime log file.
- [ ] GET /techstack returns typed, structured results (`RepoTechStackResponse`) with repository technology items.
- [ ] GET /analyze/{team_name} returns architecture markdown generated from tech stack and docs.
- [ ] GET /app-cloud-readiness/{team_name} returns a model-valid readiness payload with summary and per-repo evaluations.
- [ ] GET /tech-query returns stable guidance, including deterministic fallback and disjunctive comparisons (for example, "A or B" / "A vs B").
- [ ] GET /assessment/{team_name} runs architecture and readiness in parallel and returns a combined result with request_id and logs.
- [ ] Dashboard endpoints are available: GET /dashboard serves no-cache HTML and GET /dashboard/mock-results returns discovered output artifacts.
- [ ] Test suite passes and OpenSpec validation remains aligned with implemented behavior.

## Project Structure

```
AppAnalysisAndMigrationAssistanceTool2/
├── app/
│   ├── main.py                    # FastAPI routes and app lifecycle
│   ├── config.py                  # Environment-backed settings
│   ├── agents/                    # Repository analysis, cloud readiness, tech query, LLM loop, pydantic-ai runtime helpers
│   ├── extraction/                # Rule-based, LLM-based, and hybrid tech extraction
│   ├── github/                    # GitHub API client and repository README service
│   ├── mcp/                       # Local MCP-style server and tool registry
│   ├── models/                    # Pydantic schemas and agent step contracts
│   ├── pipeline/                  # Orchestrators for analyze/readiness/assessment/query
│   ├── tools/                     # Analysis, policy, support, and rendering helpers
│   ├── mock_data/                 # Reference fixtures (policy, sample app tech/docs)
│   └── logging/                   # Runtime logger with rolling retention
├── tests/                         # Unit and integration-focused test suite
├── output/                        # Generated architecture/readiness outputs
├── logs/                          # Runtime log files per app run
├── openspec/                      # Specifications, changes, archive, and task artifacts
├── requirements.txt
├── user-stories.md
├── AGENTS.md
├── copilot-instructions.md
└── backoutPlan.md
```

## Getting Started

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Set environment variables as needed:
   - GITHUB_TOKEN
   - GITHUB_ORG (optional for team-slug lookup defaults)
   - OPENAI_API_KEY (required for `/analyze/*` and `/app-cloud-readiness/*`; optional for deterministic-only `/tech-query` mode)
    - GUARDRAIL_MODE (optional; default `report_only`)

## Guardrail Behavior

The app enforces agent boundary guardrails with schema validation and escalation signaling.

- Input validation:
   - `tech-query` requests are validated through a typed input schema.
- Output validation:
   - Agent decision and structured outputs are validated with Pydantic models.
- Escalation path:
   - Out-of-policy or uncertain cases emit explicit guardrail escalation logs.

Default mode is `GUARDRAIL_MODE=report_only`.

- In `report_only`, user-visible outputs remain consistent with current behavior for in-policy requests.
- Escalation/refusal signals are captured through runtime logs for audit and rubric evidence.

4. Run the API:

```bash
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8003
```

5. Run tests:

```bash
.venv\Scripts\python.exe -m pytest
.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing
```

## Data Reference

`app/mock_data/` contains project fixtures used by orchestrators and tests:

- `policies/cloud_requirements.json`: policy source for support and version checks.
- `ride-sharing-app/tech_stack.json`: sample mapped team/app technology payload.
- `ride-sharing-app/docs/*.md`: sample architecture notes for synthesis.

Generated outputs are written to:

- `output/*_architecture.md`
- `output/*_cloud_readiness.json`
- `logs/app_run_*.log`
