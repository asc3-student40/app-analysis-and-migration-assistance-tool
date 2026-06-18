## Why

Repository analysis and cloud-readiness evaluation currently mix deterministic data with free-form LLM text, which makes outputs hard to validate, reuse, and compose across agents. A unified Pydantic-first contract is needed now to improve interoperability, reasoning clarity, and downstream reliability for the new combined assessment flow.

## What Changes

- Refactor `repository_analysis_agent.py` to produce validated structured output using a dedicated architecture document model, and move Markdown rendering into a separate renderer utility.
- Refactor `app_cloud_readiness_agent.py` to keep deterministic tool-driven evaluation, but generate and validate a structured summary model instead of free-form text.
- Expand `models/schema.py` with shared, reusable models for architecture output, per-tech evaluation, per-repo evaluation, cloud-readiness summary, and final app-readiness response.
- Add one retry path when LLM structured output fails validation.
- Standardize status semantics across readiness output (`PASS`, `UPGRADE_REQUIRED`, `UNSUPPORTED`, `UNKNOWN`) while preserving deterministic overall readiness aggregation.
- **BREAKING**: Cloud-readiness response shape changes from a flat top-level `summary` string to a nested structured `summary` object.

## Capabilities

### New Capabilities
- `agent-structured-output-contracts`: Defines shared Pydantic schemas and rendering contracts for interoperable repository-analysis and cloud-readiness agent outputs.

### Modified Capabilities
- `repository-architecture-analysis`: Changes repository analysis generation to structured agent output with deterministic rendering to Markdown.
- `app-cloud-readiness-evaluation`: Changes summary generation to validated structured output and updates final response contract.

## Impact

- Affected code:
  - `app/models/schema.py`
  - `app/agents/repository_analysis_agent.py`
  - `app/agents/app_cloud_readiness_agent.py`
  - orchestration/rendering call sites that consume these agent outputs
- Affected API behavior:
  - `GET /app-cloud-readiness/{team_name}` response contract updates to nested structured summary fields.
  - `GET /assessment/{team_name}` cloud-readiness sub-payload reflects the same structured summary contract.
- Dependencies:
  - Continues using existing OpenAI client and current tool registry; no new external framework introduced.