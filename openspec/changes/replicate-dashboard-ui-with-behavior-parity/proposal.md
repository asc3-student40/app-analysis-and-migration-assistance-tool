## Why

The target application needs a dashboard UI that behaves the same as the existing FastAPI dashboard so users can run and observe `/assessment` workflows visually without relearning routes, status semantics, or troubleshooting patterns. This is needed now to unblock migration and reduce operational risk caused by UI and API contract drift.

## What Changes

- Add a dashboard web surface with backend route parity: `GET /dashboard` (with no-cache headers) and static serving at `/dashboard-assets`.
- Replicate frontend asset structure and behavior parity for `index.html`, `dashboard.css`, `dashboard.js`, and `apiClient.js`.
- Preserve dashboard interaction contracts for:
  - `GET /assessment/{team_name}`
  - `POST /assessment/start/{team_name}`
  - `GET /assessment/status/{request_id}`
  - `GET /analyze/{team_name}`
  - `GET /app-cloud-readiness/{team_name}`
  - `GET /techstack?team=...`
  - `GET /tech-query?query=...`
- Add endpoint adapters when target routes differ so the dashboard-facing contract remains stable.
- Recreate behavior parity for state management, action disabling while loading, robust error extraction, stage-progress polling (~500 ms) with 8-minute timeout, stale-state clearing, and stage mapping from `[stage=...]` log markers.
- Recreate dashboard sections with parity: header/hero, inputs + run action, validation/action status, progress and checklist, empty state, cloud readiness summary, repository breakdown with filter/sort, architecture markdown + Mermaid diagram, and error section.
- Add or update automated tests for dashboard route, static serving, and adapter endpoints.

## Capabilities

### New Capabilities
- `dashboard-ui-parity`: Defines requirements for route/static serving parity, frontend structure and behavior parity, rendering parity, and dashboard UX sections.
- `dashboard-endpoint-contract-adapters`: Defines requirements for preserving dashboard API contracts through adapter endpoints when target app routes differ.
- `dashboard-parity-validation`: Defines acceptance-level and automated verification requirements for parity behavior and deterministic outcomes where practical.

### Modified Capabilities
None.

## Impact

- Affected backend surfaces:
  - `app/main.py` (dashboard route and static serving wiring)
  - potential adapter endpoints in API layer to preserve dashboard contract
- Affected frontend/static assets:
  - `index.html`, `dashboard.css`, `dashboard.js`, `apiClient.js` under dashboard static directory
- Affected endpoint consumers and orchestration UI flow:
  - `/assessment` start/status polling, cloud readiness and architecture rendering paths
- Affected dependencies and runtime:
  - Markdown rendering with `marked`
  - Diagram rendering with Mermaid
- Affected tests:
  - Route/static serving tests and adapter endpoint tests, with deterministic behavior preferred where feasible
