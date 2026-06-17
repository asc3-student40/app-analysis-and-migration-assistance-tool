## Why

Technology extraction currently identifies stack components but does not provide an application-level migration decision. Teams need a consistent, tool-driven readiness evaluation that classifies per-technology outcomes, aggregates blockers, and provides a concise but well-reasoned migration recommendation.

## What Changes

- Add an App Cloud Readiness Evaluation Agent that evaluates each extracted technology against cloud policy rules using the shared tool registry.
- Add per-technology classification flow for PASS, UPGRADE REQUIRED, REWRITE REQUIRED, and UNKNOWN outcomes.
- Add app-level aggregation rules that produce one overall readiness status: READY, UPGRADES_REQUIRED, NOT_READY, or NEEDS_ANALYSIS.
- Add LLM-backed reasoning summary generation that explains the overall decision, key blockers, required upgrades, and modernization needs.
- Add a new endpoint, `GET /app-cloud-readiness/{team_name}`, that runs orchestrated readiness evaluation and returns structured JSON.
- Persist readiness output to `output/{app_name}_cloud_readiness.json`.

## Capabilities

### New Capabilities
- `app-cloud-readiness-evaluation`: Evaluate full app technology stacks against policy, produce per-tech classification and app-level readiness decisions, and generate human-readable migration reasoning.

### Modified Capabilities
- `fastapi-project-bootstrap`: Extend API behavior with a new cloud readiness endpoint for team-based app readiness evaluation output.

## Impact

- Affected code:
  - app/agents/app_cloud_readiness_agent.py (new)
  - app/pipeline/app_cloud_readiness_orchestrator.py (new)
  - app/main.py (new endpoint)
  - tests for agent, orchestrator, and endpoint
- Reused components:
  - app/tools/policy_tools.py
  - app/tools/support_tools.py
  - app/mcp/tool_registry.py
  - app/mock_data/policies/cloud_requirements.json
- API impact:
  - New endpoint: `GET /app-cloud-readiness/{team_name}`
- Output impact:
  - New generated file: `output/{app_name}_cloud_readiness.json`
- Dependencies:
  - No external framework additions; use existing stack and current OpenAI dependency for summary generation
