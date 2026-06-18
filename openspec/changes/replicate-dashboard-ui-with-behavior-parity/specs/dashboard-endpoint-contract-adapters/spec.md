## ADDED Requirements

### Requirement: Canonical dashboard endpoint contract preservation
The system SHALL preserve dashboard API contract parity for the following operations:
- `GET /assessment/{team_name}`
- `POST /assessment/start/{team_name}`
- `GET /assessment/status/{request_id}`
- `GET /analyze/{team_name}`
- `GET /app-cloud-readiness/{team_name}`
- `GET /techstack?team=...`
- `GET /tech-query?query=...`

#### Scenario: Canonical dashboard endpoints are available
- **WHEN** the dashboard client invokes canonical contract routes
- **THEN** each route MUST be resolvable and respond with contract-compatible status and payload semantics

### Requirement: Adapter endpoints for internal route divergence
If internal target routes differ from canonical dashboard routes, the system MUST provide adapter endpoints that preserve canonical request parameters, response body shape, and status semantics expected by dashboard clients.

#### Scenario: Adapter preserves canonical behavior over divergent internal route
- **WHEN** canonical dashboard route is backed by an adapter to a different internal route
- **THEN** the adapter MUST preserve canonical parameter handling, response shape, and error semantics

### Requirement: Adapter error and timeout propagation parity
Adapter endpoints SHALL propagate downstream failures in a deterministic and diagnosable way for dashboard error extraction logic.

#### Scenario: Downstream failure is surfaced through adapter deterministically
- **WHEN** an adapter encounters a downstream timeout or processing error
- **THEN** the adapter MUST return a stable error response contract suitable for frontend error extraction and display

### Requirement: Contract-compatible query parameter handling
For query-based endpoints (`/techstack`, `/tech-query`), adapters or direct routes SHALL preserve canonical query parameter names (`team`, `query`) and expected validation behavior.

#### Scenario: Canonical query parameter names remain valid
- **WHEN** the dashboard client sends canonical query parameters to query-based endpoints
- **THEN** the system MUST process or validate them according to canonical dashboard expectations without requiring frontend parameter renaming
