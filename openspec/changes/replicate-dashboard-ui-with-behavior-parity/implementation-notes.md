## Baseline Capture

### Source parity expectations captured
- Dashboard entry route: `GET /dashboard` returns dashboard entry HTML with no-cache headers.
- Dashboard static assets: `/dashboard-assets/*` serves:
  - `index.html`
  - `dashboard.css`
  - `dashboard.js`
  - `apiClient.js`
- Frontend behavior baseline:
  - Centralized state object
  - Action disable during in-flight operations
  - Polling every ~500 ms with 8-minute timeout
  - Stage marker parsing via `[stage=...]`
  - Stale data reset before each run
  - Markdown rendering (`marked`) and diagram rendering (Mermaid)

## Canonical Dashboard API Contract

- `GET /assessment/{team_name}`
- `POST /assessment/start/{team_name}`
- `GET /assessment/status/{request_id}`
- `GET /analyze/{team_name}`
- `GET /app-cloud-readiness/{team_name}`
- `GET /techstack?team=...`
- `GET /tech-query?query=...`

## Endpoint Mapping Table

| Canonical Route | Target Internal Route | Adapter Needed | Notes |
|---|---|---|---|
| `GET /assessment/{team_name}` | `GET /assessment/{team_name}` | No | Existing endpoint retained |
| `POST /assessment/start/{team_name}` | `POST /assessment/start/{team_name}` | No | Added in this change |
| `GET /assessment/status/{request_id}` | `GET /assessment/status/{request_id}` | No | Added in this change |
| `GET /analyze/{team_name}` | `GET /analyze/{team_name}` | No | Existing endpoint retained |
| `GET /app-cloud-readiness/{team_name}` | `GET /app-cloud-readiness/{team_name}` | No | Existing endpoint retained |
| `GET /techstack?team=...` | `GET /techstack?team=...` | No | Existing endpoint retained |
| `GET /tech-query?query=...` | `GET /tech-query?query=...` | No | Existing endpoint retained |

## Migration Notes

- The dashboard frontend consumes canonical routes only through `apiClient.js` to avoid frontend route branching.
- Any future internal route divergence must be handled behind stable canonical routes.
- Status payload includes `logs` and `stage_markers` to support checklist parity and troubleshooting.

## Backout Plan

1. Remove or feature-disable `GET /dashboard` route.
2. Remove or feature-disable `/dashboard-assets` static mount.
3. Remove `POST /assessment/start/{team_name}` and `GET /assessment/status/{request_id}` endpoints.
4. Remove dashboard asset files under `app/dashboard_assets/`.
5. Re-run baseline API tests to verify no regressions to pre-existing endpoints.

## Go/No-Go Evidence

- Targeted parity tests:
  - Command: `.venv/Scripts/python.exe -m pytest tests/test_main.py -q`
  - Result: `19 passed`
- Full suite run:
  - Command: `.venv/Scripts/python.exe -m pytest`
  - Result: `117 passed, 1 warning`
- ITC.003 test execution record:
  - Command: `.venv/Scripts/python.exe -m pytest tests/ -v --tb=short --junitxml=docs/test-results.xml`
  - Artifact generated: `docs/test-results.xml`
