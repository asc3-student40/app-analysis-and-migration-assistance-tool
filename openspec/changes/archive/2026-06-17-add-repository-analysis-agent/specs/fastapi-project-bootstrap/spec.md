## ADDED Requirements

### Requirement: FastAPI app exposes repository analysis endpoint
The system SHALL expose `GET /analyze/{team_name}` behavior that runs repository architecture analysis for the requested team and returns the generated Markdown document.

#### Scenario: Analysis endpoint returns generated Markdown
- **WHEN** a client calls `GET /analyze/{team_name}` for a team with corresponding tech stack JSON and mock documentation
- **THEN** the API runs the repository analysis orchestrator and returns the generated Markdown response

#### Scenario: Analysis endpoint accepts slash-containing team names
- **WHEN** a client calls the analyze endpoint with a team identifier like `cloud-mins-demo/ride-sharing-app-team`
- **THEN** the API passes the full team identifier to the orchestrator without dropping path segments

#### Scenario: Analysis endpoint reports missing mock data clearly
- **WHEN** the orchestrator cannot find the corresponding tech stack JSON or documentation folder
- **THEN** the API returns a client-facing error response with a clear explanation of the missing input