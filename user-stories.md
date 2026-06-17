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
| US-006 | User | Ask cloud-readiness questions in natural language for a specific technology or version | Endpoint supports `GET /tech-query?query=<user_input>` and returns concise human-readable guidance with status labels (`✅`, `⚠️`, `❌`, `❓`) |
| US-006 | User | Ask cloud-readiness questions in natural language for a specific technology or version | Endpoint supports `GET /tech-query?query=<user_input>` and returns concise human-readable guidance with status labels (`✅`, `⚠️`, `❌`, `❓`) |

## OpenSpec Change Mapping

| Change | Summary | Stories Covered |
|--------|---------|----------------|
| bootstrap-fastapi-github-tech-stack-extractor | Initial project bootstrap with GitHub ingestion and baseline API | US-001, US-002 |
| add-hybrid-version-aware-techstack-api | Version-aware hybrid extraction, schema updates, and team/org API behavior | US-003, US-004, US-005 |
| add-repository-analysis-agent | Agentic AI repository architecture analysis, team-to-app mapping, orchestration pipeline, and analyze endpoint | US-001, US-003, US-004, US-005 |
| add-interactive-tech-query-agent | Natural-language tech query agent, tool-registry orchestration, `/tech-query` endpoint, local MCP server, and VS Code MCP config | US-006, US-007 |

## Planned Sessions (Capped at 5)

| Session | Goal | Candidate Deliverable |
|--------|------|------------------------|
| S1 | Expand tech-query edge-case handling | Additional tests for pass/unsupported/parse edge cases and endpoint 404/502 mapping |
| S2 | Stabilize local runtime ergonomics | One-command local startup script to avoid duplicate uvicorn process/port drift |
| S3 | Improve MCP server interoperability | Harden MCP request/response contract and add compatibility notes for VS Code clients |
| S4 | Strengthen policy evolution workflow | Add policy validation checks and change-safe migration guidelines for policy schema updates |
| S5 | Improve user-facing docs | Add root README quickstart for `/tech-query`, Swagger usage, and MCP setup troubleshooting |
