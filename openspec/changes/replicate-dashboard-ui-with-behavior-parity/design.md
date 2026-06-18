## Context

The repository currently exposes analysis and assessment endpoints through FastAPI but does not include a parity dashboard UI in this app. A source dashboard implementation already exists and is used operationally to run full assessments and monitor staged progress from backend logs. Migration requires preserving that operator workflow with minimal retraining.

Constraints:
- Existing endpoint behavior in `app/main.py` must remain stable for current API consumers.
- Dashboard contract must stay compatible with:
  - `GET /assessment/{team_name}`
  - `POST /assessment/start/{team_name}`
  - `GET /assessment/status/{request_id}`
  - `GET /analyze/{team_name}`
  - `GET /app-cloud-readiness/{team_name}`
  - `GET /techstack?team=...`
  - `GET /tech-query?query=...`
- If target/internal routes differ, adapter endpoints must preserve this public dashboard contract.
- UI behavior must remain deterministic where practical, with predictable state transitions while polling and rendering.

Stakeholders:
- Developers/operators running full reports visually.
- Maintainers responsible for API compatibility and migration safety.

## Goals / Non-Goals

**Goals:**
- Replicate route and static serving behavior with `GET /dashboard` and `/dashboard-assets/*`.
- Replicate frontend file structure and behavior parity for `index.html`, `dashboard.css`, `dashboard.js`, and `apiClient.js`.
- Preserve dashboard endpoint contract directly or via adapter endpoints.
- Preserve runtime UX behavior: centralized state, loading guards, stale-data reset, robust error extraction, stage marker mapping, 500 ms polling, and 8-minute timeout.
- Preserve rendering behavior for markdown (`marked`) and Mermaid diagrams.
- Add automated tests for dashboard route/static serving and adapter contract behavior.

**Non-Goals:**
- UI redesign, accessibility re-theme, or visual modernization beyond parity.
- New business logic in assessment/orchestrator flows.
- New API capabilities not required for dashboard parity.
- Performance optimizations unrelated to parity correctness.

## Decisions

1. Serve dashboard through FastAPI using explicit route and mounted static assets.
- Decision: Add `GET /dashboard` returning `index.html` with no-cache headers and mount static directory under `/dashboard-assets`.
- Rationale: Keeps behavior explicit and testable while matching source UX deployment assumptions.
- Alternatives considered:
  - Serve from an external CDN/app: rejected due to parity drift risk and additional deployment complexity.
  - Inline assets in one HTML response: rejected due to loss of file parity and harder testability.

2. Preserve endpoint contract by adapter layer, not frontend branching.
- Decision: Keep frontend API client aligned to canonical dashboard contract and map internally via FastAPI adapter routes only when needed.
- Rationale: Frontend remains stable and portable; backend absorbs integration differences.
- Alternatives considered:
  - Conditional route maps in frontend by environment: rejected because it increases drift and test matrix complexity.
  - Renaming existing core endpoints: rejected due to backward compatibility risk.

3. Implement frontend with single state container and explicit render pipeline.
- Decision: Maintain a centralized state object and pure-ish render/update helpers for sections: status, progress, summary, repository list, architecture, and errors.
- Rationale: Matches requested behavior parity and avoids stale/partial UI updates during rapid polling.
- Alternatives considered:
  - Introduce a frontend framework: rejected to keep scope minimal and parity-focused.
  - Ad hoc DOM mutation without state model: rejected because it weakens behavior determinism.

4. Polling and progress mapping based on status endpoint and stage markers.
- Decision: Poll `/assessment/status/{request_id}` every ~500 ms, stop at terminal states or 8 minutes, and parse `[stage=...]` markers to update a staged checklist.
- Rationale: Mirrors existing operational behavior and preserves troubleshooting cues used by operators.
- Alternatives considered:
  - WebSocket/SSE upgrade: rejected as out-of-scope redesign.
  - Coarser polling interval (1-2 s): rejected for parity mismatch.

5. Rendering dependencies are retained with controlled initialization.
- Decision: Keep `marked` for markdown and Mermaid for architecture diagrams; initialize Mermaid idempotently and render safely on data change.
- Rationale: Ensures architecture section parity with low migration risk.
- Alternatives considered:
  - Server-rendered markdown/diagrams: rejected due to behavior mismatch and additional backend complexity.

6. Testing emphasizes contract and parity invariants.
- Decision: Add/update tests covering dashboard route headers, static asset serving paths, adapter endpoint compatibility, and deterministic response semantics where feasible.
- Rationale: Catches migration regressions early with automatable checks.
- Alternatives considered:
  - Manual-only parity validation: rejected as insufficient for long-term maintainability.

## Risks / Trade-offs

- [Risk] Stage marker formats vary across logs and break checklist mapping. -> Mitigation: implement tolerant parser with safe fallback stage and unit tests over representative log samples.
- [Risk] Adapter endpoints diverge from internal route evolution. -> Mitigation: add adapter contract tests and document a single mapping table in code comments/tests.
- [Risk] Polling every 500 ms adds avoidable load under heavy concurrency. -> Mitigation: enforce stop conditions strictly, cap polling to 8 minutes, and avoid duplicate active pollers per request.
- [Risk] Mermaid rendering fails for malformed diagram text. -> Mitigation: isolate rendering errors and surface non-fatal UI error section while preserving other panels.
- [Risk] No-cache behavior omitted in some deployment paths. -> Mitigation: explicit response headers on `GET /dashboard` and route-level test assertions.

## Migration Plan

1. Add dashboard static asset directory and parity assets (`index.html`, `dashboard.css`, `dashboard.js`, `apiClient.js`).
2. Add `GET /dashboard` route with no-cache headers and mount `/dashboard-assets` static serving.
3. Implement/validate canonical dashboard API calls in `apiClient.js`.
4. If needed, add adapter endpoints to preserve canonical dashboard routes while forwarding to internal handlers.
5. Add tests for dashboard route headers, static assets, and adapter parity contracts.
6. Run targeted and full test suites, then rollout.

Rollback / Backout Plan:
- Remove or feature-disable dashboard route/static mount and adapters.
- Keep pre-existing API endpoints untouched.
- Revert dashboard static assets and associated test additions in one change set.
- Validate baseline API tests remain green post-backout.

Migration Notes for Endpoint Adapters:
- Maintain a documented one-to-one mapping from canonical dashboard contract to target internal routes.
- Preserve request/response shape, status codes, and error payload style expected by dashboard JS.
- Ensure adapter timeouts and error propagation are transparent and deterministic.

## Open Questions

- Are there any existing target-app endpoint differences already known that require mandatory adapters on day one?
- Should dashboard route exposure be behind a feature flag for staged rollout, or enabled by default?
- Do we need snapshot-based visual parity checks in CI, or are DOM/API contract tests sufficient for this phase?
