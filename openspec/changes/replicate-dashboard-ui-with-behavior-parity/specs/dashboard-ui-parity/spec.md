## ADDED Requirements

### Requirement: Dashboard entry route and cache control parity
The system SHALL expose `GET /dashboard` and return the dashboard entry document with no-cache headers that prevent stale UI delivery.

#### Scenario: Dashboard route returns no-cache entry document
- **WHEN** a client requests `GET /dashboard`
- **THEN** the response MUST return success with the dashboard entry HTML and explicit no-cache headers

### Requirement: Static asset serving parity for dashboard
The system SHALL serve dashboard static files from `/dashboard-assets/*` and make `index.html`, `dashboard.css`, `dashboard.js`, and `apiClient.js` available through that static path.

#### Scenario: Required dashboard assets are retrievable
- **WHEN** a client requests each required asset under `/dashboard-assets`
- **THEN** the system MUST return each file with a successful static response

### Requirement: Dashboard visual section parity
The dashboard UI SHALL render the following sections with behavior-equivalent structure: header/hero, inputs and run action, validation/action status, progress bar and staged checklist, empty state, cloud readiness summary, repository breakdown with filter/sort, architecture markdown with Mermaid diagram, and error section.

#### Scenario: Full dashboard sections appear after run
- **WHEN** a user runs a full report and assessment data is available
- **THEN** the UI MUST display each required section with parity-equivalent content behavior

### Requirement: Centralized state and loading guard parity
The dashboard frontend SHALL manage run data through a centralized state object, clear stale data before a new run, and disable conflicting actions while asynchronous operations are in progress.

#### Scenario: New run clears stale data and blocks duplicate actions
- **WHEN** a user starts a new run while previous result data exists
- **THEN** the UI MUST clear stale rendered content and prevent duplicate run actions until the active operation completes

### Requirement: Polling and stage checklist behavior parity
The dashboard frontend SHALL poll assessment status approximately every 500 milliseconds, stop polling at terminal status or after 8 minutes, and map `[stage=...]` log markers to staged checklist updates.

#### Scenario: Polling updates stage checklist and terminates at completion
- **WHEN** status responses include staged log markers and then a terminal state
- **THEN** the UI MUST update checklist progress from markers and stop polling when terminal state is reached

### Requirement: Markdown and Mermaid rendering parity
The dashboard frontend SHALL render architecture markdown using `marked` and render Mermaid diagrams from architecture diagram content while isolating render failures to the error section.

#### Scenario: Markdown and diagram render with graceful failure isolation
- **WHEN** architecture content includes markdown and Mermaid diagram text
- **THEN** markdown MUST render, Mermaid MUST attempt diagram rendering, and any render failure MUST surface in error UI without collapsing other sections
