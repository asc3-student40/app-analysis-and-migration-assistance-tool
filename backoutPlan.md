# Backout Plan - App Analysis and Migration Assistance Tool

This plan describes how to safely back out changes for this FastAPI-based capstone app.

## 1. Stable Baseline

Update this table whenever a release candidate is validated.

| Field | Value |
|-------|-------|
| Last stable commit hash | [fill after green test and coverage run] |
| Branch | [e.g., main or release branch] |
| Date validated | |
| Validated by | |

## 2. Component Scope

This repository includes:

- API entrypoint and routes in app/main.py
- Agents in app/agents/:
	- repository_analysis_agent.py
	- app_cloud_readiness_agent.py
	- tech_query_agent.py
	- llm_execution.py
	- pydantic_ai_runtime.py
- Orchestrators in app/pipeline/
- MCP server and tool registry in app/mcp/
- Runtime logging in app/logging/runtime_logger.py
- Tests in tests/

Primary user-facing routes impacted by rollbacks:

- GET /
- GET /techstack
- GET /analyze/{team_name:path}
- GET /tech-query
- GET /app-cloud-readiness/{team_name:path}
- GET /assessment/{team_name:path}
- GET /dashboard
- GET /dashboard/mock-results

## 3. Rollback Triggers

Initiate rollback when one or more of these occurs after a deployment/update:

- API returns repeated 5xx for core routes.
- Agent flows fail to produce model-valid outputs.
- Required LLM paths (repository analysis synthesis or cloud-readiness summary) fail repeatedly.
- MCP assessment path fails or hangs consistently.
- Runtime logging shows repeated orchestration or tool invocation failures.
- Test suite or coverage gate fails on release branch.

## 4. Revert Procedure

### Step 1 - Confirm and contain

1. Reproduce the failure locally from current commit.
2. If a live app instance is running unstable, stop the server process before code rollback.
3. Record the failing endpoint and timestamp to correlate with logs under logs/app_run_*.log.

### Step 2 - Identify known good target

1. Review recent commits and select last known good commit with passing tests.
2. Prefer reverting the smallest bad commit set.

### Step 3 - Apply rollback

Preferred approach (history-preserving):

1. Run git revert for offending commit(s).
2. Resolve conflicts.
3. Push rollback commit.

Fallback approach (use only with explicit team agreement):

1. Reset branch to known good commit.
2. Force-push with lease.

### Step 4 - Post-rollback verification

Run the following from repo root:

1. .venv\Scripts\python.exe -m pytest
2. .venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing

Smoke-check API behavior:

1. Start server with .venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8003
2. Confirm GET / returns status ok and log file path.
3. Confirm GET /assessment/{team_name} returns combined payload with request_id and logs.

### Step 5 - Document incident

| Field | Value |
|-------|-------|
| Incident date/time | |
| Failed commit(s) | |
| Rolled back to | |
| Root cause summary | |
| Preventive action items | |
| Owner | |

## 5. Data and Environment Considerations

- This app primarily reads GitHub and policy/mock inputs; no database migrations are currently required for rollback.
- If failure is caused by missing or invalid environment values (for example OPENAI_API_KEY, GITHUB_TOKEN, GITHUB_ORG), correct configuration before reverting code.
- OPENAI_API_KEY is required for repository architecture analysis and cloud-readiness summary generation; missing key is a configuration failure, not necessarily a code regression.
- Do not modify fixture files in app/mock_data during emergency rollback unless fixture corruption is the root cause.

## 6. Communication Plan

Notify these roles immediately when rollback starts:

| Role | Name | Contact |
|------|------|---------|
| Incident lead | | |
| API owner | | |
| Agent/orchestration owner | | |
| QA/test owner | | |

After rollback, share:

1. Commit hash restored.
2. Verification evidence (tests, coverage, route smoke checks).
3. Follow-up fix timeline.

## 7. Definition of Recovery

Rollback is complete only when all are true:

1. Core API routes respond without regression.
2. Agent outputs validate against existing Pydantic models.
3. Full test suite passes.
4. Coverage command completes without new failures.
5. Incident log table is filled and owners assigned.
