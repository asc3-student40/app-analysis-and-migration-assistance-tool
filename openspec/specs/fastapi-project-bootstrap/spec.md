# fastapi-project-bootstrap

## Purpose
Define the baseline FastAPI application structure and startup behavior for this project.

## Requirements

### Requirement: Project uses modular FastAPI structure
The system SHALL provide a modular Python project structure rooted at `app/` with explicit module separation for configuration, GitHub integration, models, constants, and app entrypoint.

#### Scenario: Standard structure is present
- **WHEN** a developer inspects the generated project tree
- **THEN** the structure includes `app/main.py`, `app/config.py`, `app/github/client.py`, `app/github/service.py`, `app/models/schema.py`, and `app/constants/tech_keywords.py`

### Requirement: FastAPI app initializes with placeholder endpoint
The system SHALL initialize a FastAPI application with a placeholder endpoint, a team-query tech stack endpoint, a technology policy query endpoint, and an app cloud readiness evaluation endpoint.

#### Scenario: Health-style placeholder endpoint responds
- **WHEN** a client calls the placeholder endpoint
- **THEN** the API returns a valid JSON response indicating the service is available

#### Scenario: Team-query endpoint returns extraction results
- **WHEN** a client calls `GET /techstack?team=<org-name>` for org-wide extraction
- **THEN** the API fetches org repositories, extracts version-aware technology items from README content, and returns structured JSON with team and per-repo results

#### Scenario: Team-slug endpoint query returns extraction results
- **WHEN** a client calls `GET /techstack?team=<team-slug>&org=<org-name>`
- **THEN** the API fetches repositories for that org team, extracts version-aware technology items from README content, and returns structured JSON with team and per-repo results

#### Scenario: Tech-query endpoint returns policy evaluation response
- **WHEN** a client calls `GET /tech-query?query=<user_input>`
- **THEN** the API invokes the tech query orchestrator and returns concise human-readable policy evaluation text for the interpreted query

#### Scenario: App cloud readiness endpoint returns aggregated readiness output
- **WHEN** a client calls `GET /app-cloud-readiness/{team_name}` for a team with corresponding extracted tech stack data
- **THEN** the API invokes the app cloud readiness orchestrator and returns structured JSON with per-technology evaluations and overall app readiness status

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
