## Why

The project currently extracts structured technology stacks from GitHub repository README data, but it does not synthesize that information with broader project documentation into architecture-level analysis. Adding a repository analysis agent will turn existing tech stack output and mock markdown documentation into a reusable architecture document for each mapped application.

## What Changes

- Add a repository analysis AI agent that combines tech stack JSON with multiple markdown documents and generates a structured Markdown architecture document.
- Add reusable analysis tools for document merging, agent input preparation, team-to-app mapping, and markdown loading from mock data folders.
- Add an orchestration pipeline that derives the application name from a GitHub team identifier, loads matching mock documentation, runs the agent, and saves generated architecture output.
- Add `GET /analyze/{team_name}` to trigger repository analysis and return generated Markdown.
- Preserve existing extraction, GitHub, and schema modules unless integration requires importing the new orchestrator from the FastAPI entrypoint.

## Capabilities

### New Capabilities
- `repository-architecture-analysis`: Generates structured architecture documentation from tech stack JSON and unstructured markdown documentation, including team-to-app mock data mapping and saved Markdown output.

### Modified Capabilities
- `fastapi-project-bootstrap`: Add API behavior for `GET /analyze/{team_name}` to run repository architecture analysis and return generated Markdown.

## Impact

- Affected code: `app/agents/repository_analysis_agent.py`, `app/tools/analysis_tools.py`, `app/pipeline/repository_analysis_orchestrator.py`, and `app/main.py`.
- Affected data paths: `app/mock_data/{app_name}/docs/` for input markdown and `output/{app_name}_architecture.md` for generated analysis output.
- API impact: adds a new GET endpoint while keeping existing endpoints unchanged.
- Dependency impact: uses the existing OpenAI dependency and does not introduce an external agent framework.