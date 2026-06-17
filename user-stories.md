# User Stories — GitHub Tech Stack Extraction App

These user stories define the current scope of this project.

## Current Implemented Stories

| ID | Role | Need | Acceptance Signal |
|----|------|------|-------------------|
| US-001 | Developer | Start from a clean and modular FastAPI project structure | App contains modular folders and files for main API, config, GitHub client/service, models, and constants; root endpoint responds successfully |
| US-002 | Developer | Fetch repositories and README content from GitHub to prepare extraction input | Service can fetch org repos and per-repo README content with structured output and graceful handling of per-repo failures |
| US-003 | User | Extract technologies from README files with versions where available | Hybrid extraction returns a list of items in the form `{ name, version }`, using rule-based extraction first and LLM fallback when needed |
| US-004 | User | Query tech stack results through API for a full org or a specific team | Endpoint supports org mode and team mode, returning structured response `{ team, results: [{ repo_name, tech_stack }] }` |
| US-005 | User | Use common technology naming from README files across real-world formats | Technology constants include frontend, backend, database, DevOps, and testing tools used in current test repos |

## OpenSpec Change Mapping

| Change | Summary | Stories Covered |
|--------|---------|----------------|
| bootstrap-fastapi-github-tech-stack-extractor | Initial project bootstrap with GitHub ingestion and baseline API | US-001, US-002 |
| add-hybrid-version-aware-techstack-api | Version-aware hybrid extraction, schema updates, and team/org API behavior | US-003, US-004, US-005 |

## Upcoming Stories (To Be Filled)

| ID | Role | Need | Acceptance Signal |
|----|------|------|-------------------|
| US-006 |  |  |  |
| US-007 |  |  |  |
| US-008 |  |  |  |
| US-009 |  |  |  |
| US-010 |  |  |  |
