# User Stories - App Analysis and Migration Assistance Tool

This file reflects the implemented app behavior and keeps the backlog grouped into 5 sessions.

## Session 1 - API Foundation and Runtime Lifecycle

| ID | Role | Need | Acceptance Criteria |
|----|------|------|---------------------|
| S1-US-01 | Platform Engineer | Run a single FastAPI service that exposes all app capabilities | `GET /` returns `status`, `message`, and active `log_file` |
| S1-US-02 | Operator | Capture startup/shutdown and runtime logs for troubleshooting | Runtime logging initializes on app lifespan start, closes on shutdown, and writes to `logs/app_run_*.log` with retention control |
| S1-US-03 | API Consumer | Receive consistent HTTP errors from orchestrators | Endpoints map validation/missing-resource/runtime failures to 400/404/502 with actionable error details |
| S1-US-04 | Reviewer | Open dashboard UI and inspect generated artifacts without stale cache | `GET /dashboard` serves no-cache HTML and `GET /dashboard/mock-results` lists available PDF/JSON/Markdown outputs |

## Session 2 - GitHub Ingestion and Tech Stack Extraction

| ID | Role | Need | Acceptance Criteria |
|----|------|------|---------------------|
| S2-US-01 | Developer | Pull repository README inputs from GitHub org/team sources | GitHub service supports org-wide and team-scoped repo lookup paths |
| S2-US-02 | Developer | Extract normalized technologies and versions from README content | Hybrid extraction produces items in `{ name, version }` shape using rule-based + LLM-aware fallback logic |
| S2-US-03 | API Consumer | View extracted stack per repository as structured response | `GET /techstack?team=...` returns `RepoTechStackResponse` with typed `team` and `results[]` |

## Session 3 - Repository Architecture Analysis

| ID | Role | Need | Acceptance Criteria |
|----|------|------|---------------------|
| S3-US-01 | Architect | Generate architecture analysis from tech stack + docs | `GET /analyze/{team_name}` runs repository analysis orchestrator and returns markdown |
| S3-US-02 | Architect | Receive strongly typed architecture payload before rendering | Agent validates synthesized output with `ArchitectureDoc` Pydantic model |
| S3-US-03 | Project Team | Persist architecture deliverable for review | Output markdown is saved to `output/{app_name}_architecture.md` |

## Session 4 - Cloud Readiness and Policy Querying

| ID | Role | Need | Acceptance Criteria |
|----|------|------|---------------------|
| S4-US-01 | Migration Lead | Evaluate app readiness against cloud policy | `GET /app-cloud-readiness/{team_name}` returns app-level summary and per-repo evaluations |
| S4-US-02 | Migration Lead | Ensure readiness output is structured and validated | Response conforms to `AppCloudReadinessResponse` shape (`summary`, `repos`, `tech_evaluation`) and summary stage is LLM-generated with schema validation and retry |
| S4-US-03 | Analyst | Ask natural-language policy questions and get direct guidance | `GET /tech-query?query=...` returns plain-text recommendation with support/upgrade/unsupported/unknown outcomes |
| S4-US-04 | Analyst | Compare multiple technology options in one prompt without unstable drift | Disjunctive prompts (for example, `A or B`, `A vs B`) use deterministic per-technology comparison and return stable comparative guidance |

## Session 5 - Agentic Orchestration, MCP Tooling, and Assessment

| ID | Role | Need | Acceptance Criteria |
|----|------|------|---------------------|
| S5-US-01 | AI Engineer | Run tool-driven agent loops with observable step traces | Agents are constructed with pydantic-ai and use guarded LLM tool-execution loops that emit step/action logs with request IDs |
| S5-US-02 | Integrator | Invoke policy and orchestrator tools through MCP-style interface | MCP server supports `list_tools`, `call_tool`, stdio mode, and tool argument validation |
| S5-US-03 | Decision Maker | Get a single combined assessment view | `GET /assessment/{team_name}` runs architecture + cloud-readiness in parallel and returns merged payload with captured logs |

## Pydantic Model Coverage Reference

The app currently defines and uses these key models in runtime flows:

- `RepoTechStackResponse`, `RepoTechStack`, `TechItem` for extraction responses.
- `ArchitectureDoc` for architecture synthesis validation and rendering.
- `TechEvaluation`, `RepoEvaluation`, `CloudReadinessSummary`, `AppCloudReadinessResponse` for cloud readiness outcomes.
- `AppCloudReadiness`, `TechQueryParseResult`, `TechQueryResponse`, and `AgentDecision` for validated summary/query/decision boundaries.

## Current Endpoint Coverage Map

| Endpoint | Primary Story Coverage |
|----------|------------------------|
| `GET /` | S1-US-01, S1-US-02 |
| `GET /techstack` | S2-US-01, S2-US-02, S2-US-03 |
| `GET /analyze/{team_name}` | S3-US-01, S3-US-02, S3-US-03 |
| `GET /tech-query` | S4-US-03, S5-US-01 |
| `GET /app-cloud-readiness/{team_name}` | S4-US-01, S4-US-02 |
| `GET /assessment/{team_name}` | S5-US-02, S5-US-03 |
| `GET /dashboard` | S1-US-04 |
| `GET /dashboard/mock-results` | S1-US-04 |
