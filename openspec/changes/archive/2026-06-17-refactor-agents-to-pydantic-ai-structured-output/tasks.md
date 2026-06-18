## 1. Unified Schema Contracts

- [x] 1.1 Add `ArchitectureDoc`, `TechEvaluation`, `RepoEvaluation`, `CloudReadinessSummary`, and `AppCloudReadinessResponse` models to `app/models/schema.py` with required field types and literals.
- [x] 1.2 Add model-level validation coverage tests to ensure invalid payloads are rejected and valid payloads pass.

## 2. Repository Analysis Agent Refactor

- [x] 2.1 Refactor `app/agents/repository_analysis_agent.py` to request and return validated `ArchitectureDoc` structured output instead of final Markdown text.
- [x] 2.2 Add one-retry structured-output validation handling for repository analysis generation.
- [x] 2.3 Add renderer utility `render_architecture_markdown(ArchitectureDoc)` and update orchestrator flow to render Markdown outside the agent.
- [x] 2.4 Add tests for renderer section ordering, duplicate-section prevention, and Mermaid inclusion.

## 3. Cloud Readiness Agent Refactor

- [x] 3.1 Keep existing deterministic tool evaluation logic and map per-tech statuses to `PASS`, `UPGRADE_REQUIRED`, `UNSUPPORTED`, and `UNKNOWN`.
- [x] 3.2 Replace free-text summary generation in `app/agents/app_cloud_readiness_agent.py` with validated `CloudReadinessSummary` structured output.
- [x] 3.3 Implement one-retry validation handling and deterministic fallback for malformed summary payloads.
- [x] 3.4 Return final payload using `AppCloudReadinessResponse` shape (`app_name`, structured `summary`, `repos`).

## 4. Orchestration and API Compatibility Updates

- [x] 4.1 Update orchestrators and endpoint response handling to consume model-backed outputs without changing endpoint routes.
- [x] 4.2 Update `/app-cloud-readiness/{team_name}` and `/assessment/{team_name}` response tests for nested structured summary format.
- [x] 4.3 Ensure MCP/server/tool wiring remains unchanged and validate no regression in existing tool-based evaluation paths.

## 5. Validation and Regression Testing

- [x] 5.1 Add or update unit tests for both agents covering schema validation success/failure, retry behavior, and fallback behavior.
- [x] 5.2 Run full pytest suite and confirm existing analysis, readiness, endpoint, and MCP tests remain green.