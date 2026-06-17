# App Analysis and Migration Assistance Tool

## Scenario

This project is a FastAPI-based analysis assistant for cloud migration planning. It ingests
repository README content, extracts technology stacks, generates architecture analysis, evaluates
cloud readiness against policy, and answers natural-language technology policy questions.

The app supports both deterministic and LLM-assisted agent flows. Deterministic policy comparison
remains the baseline source of truth, while LLM paths are used for structured synthesis and
summarization when configured.

## Acceptance Criteria

- [ ] API starts successfully and root health endpoint returns status plus active runtime log file.
- [ ] GET /techstack returns typed, structured results (`RepoTechStackResponse`) with repository tech items.
- [ ] GET /analyze/{team_name} returns architecture markdown generated from tech stack + docs.
- [ ] GET /app-cloud-readiness/{team_name} returns model-valid readiness payload with summary and repo evaluations.
- [ ] GET /tech-query returns clear recommendation text for supported, upgrade-required, unsupported, and unknown cases.
- [ ] GET /assessment/{team_name} runs architecture and readiness in parallel and returns combined result with request_id and logs.
- [ ] Tool-driven agent flows handle failures safely and fall back to deterministic behavior where implemented.
- [ ] Runtime logging writes per-run log files under logs/ with startup/shutdown lifecycle markers.
- [ ] Test suite passes with coverage reporting enabled.
- [ ] OpenSpec artifacts stay aligned with implemented behavior.

## Project Structure

```
AppAnalysisAndMigrationAssistanceTool2/
├── app/
│   ├── main.py                    # FastAPI routes and app lifecycle
│   ├── config.py                  # Environment-backed settings
│   ├── agents/                    # Repository analysis, cloud readiness, tech query, LLM loop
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
   - OPENAI_API_KEY (optional for LLM-assisted paths)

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
