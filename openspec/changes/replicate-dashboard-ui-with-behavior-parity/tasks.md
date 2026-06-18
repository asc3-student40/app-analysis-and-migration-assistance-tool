## 1. Contract Baseline and Parity Inputs

- [x] 1.1 Capture source dashboard route/static behavior and required frontend asset baseline (`index.html`, `dashboard.css`, `dashboard.js`, `apiClient.js`)
- [x] 1.2 Document canonical dashboard API contract for assessment, analysis, readiness, techstack, and tech-query interactions
- [x] 1.3 Create endpoint mapping table from canonical dashboard routes to target internal routes and mark adapter-needed paths

## 2. Backend Route and Static Serving Parity

- [x] 2.1 Add `GET /dashboard` route that serves dashboard entry HTML with explicit no-cache headers
- [x] 2.2 Mount dashboard static directory at `/dashboard-assets` and verify required file path resolution
- [x] 2.3 Ensure backend wiring preserves existing endpoint behavior for non-dashboard API consumers

## 3. Frontend Structure and Runtime Behavior Parity

- [x] 3.1 Add dashboard frontend assets with parity structure and references (`index.html`, `dashboard.css`, `dashboard.js`, `apiClient.js`)
- [x] 3.2 Implement centralized dashboard state object and clear stale state before each new run
- [x] 3.3 Implement loading guards to disable conflicting actions during in-flight operations
- [x] 3.4 Implement polling at ~500 ms for `/assessment/status/{request_id}` with terminal-state stop and 8-minute timeout
- [x] 3.5 Implement stage checklist mapping from `[stage=...]` log markers with tolerant fallback handling
- [x] 3.6 Implement robust error extraction and display in dedicated error section
- [x] 3.7 Implement parity rendering for required sections: header/hero, inputs/run action, validation/status, progress/checklist, empty state, cloud summary, repository filter/sort, architecture markdown and diagram
- [x] 3.8 Integrate `marked` and Mermaid rendering with graceful failure isolation

## 4. Endpoint Adapter Implementation (If Required)

- [x] 4.1 Implement adapter endpoints for any canonical dashboard routes that differ from target internal routes
- [x] 4.2 Preserve canonical parameter names (`team`, `query`) and response/error semantics in adapter responses
- [x] 4.3 Ensure adapter error and timeout propagation is deterministic and diagnosable for frontend handling

## 5. Verification and Acceptance

- [x] 5.1 Add/update automated tests for `GET /dashboard` response and no-cache header assertions
- [x] 5.2 Add/update automated tests for `/dashboard-assets` static serving of all required frontend assets
- [x] 5.3 Add/update automated tests for adapter contract compatibility (routes, params, statuses, payload/error shape)
- [x] 5.4 Add runtime behavior tests/checks for stale-data clearing, loading guards, polling cadence/timeout, and stage checklist updates
- [x] 5.5 Add rendering tests/checks for markdown and Mermaid behavior, including graceful error handling
- [x] 5.6 Ensure tests use deterministic fixtures/mocks where practical to minimize flakiness

## 6. Rollout, Backout, and Migration Notes

- [x] 6.1 Document migration notes for adapter mapping and canonical-to-internal route contracts
- [x] 6.2 Document rollback/backout procedure to disable/remove dashboard route, static serving, and adapters safely
- [x] 6.3 Run targeted parity tests and full test suite, then capture go/no-go evidence for deployment
