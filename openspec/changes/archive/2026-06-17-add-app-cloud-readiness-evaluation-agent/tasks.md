## 1. App Cloud Readiness Agent

- [x] 1.1 Create `app/agents/app_cloud_readiness_agent.py` with `AppCloudReadinessAgent` entrypoint accepting extracted tech stack input and policy data.
- [x] 1.2 Implement per-technology evaluation flow using registry tools (`check_tech_support`, `get_minimum_version`, `compare_versions`, `generate_recommendation`).
- [x] 1.3 Implement per-tech status mapping to PASS, UPGRADE_REQUIRED, REWRITE_REQUIRED, and UNKNOWN.
- [x] 1.4 Implement app-level aggregation precedence logic to derive READY, UPGRADES_REQUIRED, NOT_READY, or NEEDS_ANALYSIS.
- [x] 1.5 Add summary-generation step that produces concise reasoning from computed evaluation results without mutating deterministic statuses.

## 2. Orchestration and Output

- [x] 2.1 Create `app/pipeline/app_cloud_readiness_orchestrator.py` to load policy and fresh extracted stack data from live GitHub README extraction, then register required tools.
- [x] 2.2 Implement orchestrator invocation of `AppCloudReadinessAgent` and structured JSON response assembly.
- [x] 2.3 Persist readiness output to `output/{app_name}_cloud_readiness.json`.
- [x] 2.4 Add error handling for missing extractor output, missing policy file, and malformed input payloads.

## 3. API Integration

- [x] 3.1 Add `GET /app-cloud-readiness/{team_name}` endpoint in `app/main.py`.
- [x] 3.2 Wire endpoint to app cloud readiness orchestrator and return structured JSON output.
- [x] 3.3 Add clear HTTP error mapping for invalid team input and missing upstream artifacts.

## 4. Tests and Validation

- [x] 4.1 Add unit tests for `AppCloudReadinessAgent` per-tech classification and aggregate status precedence.
- [x] 4.2 Add unit tests for reasoning-summary generation path and deterministic-field stability.
- [x] 4.3 Add orchestrator tests for file loading, tool registration, output persistence, and failure paths.
- [x] 4.4 Add API tests for `GET /app-cloud-readiness/{team_name}` success and error responses.
- [x] 4.5 Run full test suite and verify existing endpoints remain unaffected.
