# User Stories — GitHub Tech Stack and Agentic Architecture Analysis App

These user stories define the current scope of this project.

## Current Implemented Stories

| ID | Role | Need | Acceptance Signal |
|----|------|------|-------------------|
| US-001 | Developer | Start from a clean and modular FastAPI project structure that supports both extraction and analysis workflows | App contains modular folders and files for API, config, GitHub client/service, extraction, tools, pipeline, and agents; root endpoint responds successfully |
| US-002 | Developer | Fetch repositories and README content from GitHub to prepare extraction input for downstream analysis | Service can fetch org repos and per-repo README content with structured output and graceful handling of per-repo failures |
| US-003 | User | Extract technologies from README files with versions where available, then use this structured output for architecture analysis | Hybrid extraction returns a list of items in the form `{ name, version }`, using rule-based extraction first and LLM fallback when needed |
| US-004 | User | Generate architecture documentation through an agentic AI endpoint using team-driven mapping to mock app docs | Endpoint supports `GET /analyze/{team_name}` including slash-containing team names, derives app name by removing `-team`, loads `mock_data/{app_name}/docs`, and returns generated Markdown |
| US-005 | User | Receive a clear architecture analysis with distinct representations for system structure and data flow | Generated document includes required sections plus an Architecture Diagram and a separate Data Flow representation, and is saved to `output/{app_name}_architecture.md` |

## OpenSpec Change Mapping

| Change | Summary | Stories Covered |
|--------|---------|----------------|
| bootstrap-fastapi-github-tech-stack-extractor | Initial project bootstrap with GitHub ingestion and baseline API | US-001, US-002 |
| add-hybrid-version-aware-techstack-api | Version-aware hybrid extraction, schema updates, and team/org API behavior | US-003, US-004, US-005 |
| add-repository-analysis-agent | Agentic AI repository architecture analysis, team-to-app mapping, orchestration pipeline, and analyze endpoint | US-001, US-003, US-004, US-005 |

## Upcoming Stories (To Be Filled)

| ID | Role | Need | Acceptance Signal |
|----|------|------|-------------------|
| US-006 |  |  |  |
| US-007 |  |  |  |
| US-008 |  |  |  |
| US-009 |  |  |  |
| US-010 |  |  |  |
