## Context

The current FastAPI service extracts version-aware technology stacks from GitHub README content and returns structured JSON by team or organization. The repository also includes mock markdown documentation under `app/mock_data/ride-sharing-app/docs/`, but there is no pipeline that combines extracted tech stack data with those unstructured documents to produce architecture documentation.

The requested change adds a lightweight repository analysis path while keeping existing extraction, GitHub, and schema modules stable. The new flow should derive an application folder from the incoming GitHub team identifier, load matching markdown documents, send both the tech stack JSON and merged documentation to an OpenAI-backed agent, and save the generated Markdown architecture document.

## Goals / Non-Goals

**Goals:**
- Add modular files under `app/agents/`, `app/tools/`, and `app/pipeline/` for analysis-specific behavior.
- Derive `app_name` from a team value such as `cloud-mins-demo/ride-sharing-app-team` by taking the final path segment and removing a trailing `-team` suffix.
- Load markdown documents from `app/mock_data/{app_name}/docs/` and generate architecture Markdown saved to `output/{app_name}_architecture.md`.
- Add `GET /analyze/{team_name}` behavior that runs the orchestrator and returns generated Markdown.
- Keep OpenAI usage deterministic and simple, with a stable system prompt and no external agent framework.

**Non-Goals:**
- Replace or redesign existing tech stack extraction logic.
- Introduce LangChain, workflow engines, async execution, queues, databases, or new persistent storage beyond generated Markdown files.
- Infer technologies or services that are not supported by the input tech stack JSON or markdown documentation.
- Implement live GitHub discovery inside the architecture-analysis pipeline unless the caller supplies or generates tech stack JSON through existing behavior.

## Decisions

1. Use a small `RepositoryAnalysisAgent` class around the existing OpenAI dependency.

   Rationale: The codebase already calls the OpenAI Responses API directly in `app/extraction/llm_based.py`. Mirroring that pattern keeps implementation readable and testable.

   Alternative considered: Introduce an agent framework. This was rejected because the requirements explicitly prohibit external agent frameworks and the workflow is a single deterministic prompt call.

2. Put reusable data preparation in `app/tools/analysis_tools.py`.

   Rationale: `derive_app_name`, `merge_documents`, `prepare_agent_input`, and `load_markdown_files` are pure or near-pure utilities that can be tested independently from the OpenAI call and FastAPI endpoint.

   Alternative considered: Keep these helpers inside the orchestrator. This was rejected because the team-to-app mapping is important business logic and should be easy to test directly.

3. Use a file-based orchestrator in `app/pipeline/repository_analysis_orchestrator.py`.

   Rationale: The requested flow is sequential: load tech stack JSON, derive app name, load docs, call the agent, and write output. A simple function or class in a pipeline module is enough.

   Alternative considered: Build a generic pipeline abstraction. This was rejected as unnecessary for one linear workflow.

4. Use app-name-derived paths for both tech stack input and generated output.

   Rationale: The mapping requirement is designed to support multiple apps using `mock_data/{app_name}/docs/`. The orchestrator should derive the app name once and use it consistently for locating documentation and naming output.

   The implementation should use a clear, documented tech stack JSON path such as `app/mock_data/{app_name}/tech_stack.json`, unless tests provide the tech stack payload directly through an injected loader. If the file is missing, the orchestrator should raise a clear error rather than silently generating incomplete analysis.

   Alternative considered: Require callers to pass the full documentation path. This was rejected because it bypasses the required dynamic team-to-app mapping behavior.

5. Define the analyze route to accept team identifiers that contain slashes.

   Rationale: A team value like `cloud-mins-demo/ride-sharing-app-team` contains `/`. FastAPI must use path-style capture, such as `/analyze/{team_name:path}`, while preserving the intended external endpoint shape.

   Alternative considered: Use a query parameter. This was rejected because the requirement names `GET /analyze/{team_name}`.

## Risks / Trade-offs

- Missing tech stack JSON or documentation folder -> The orchestrator returns a clear error, and the API translates it into an appropriate client error.
- OpenAI API key absent or model call fails -> The agent should raise a clear runtime error for analysis generation, rather than returning a misleading empty architecture document.
- AI output can vary -> Use a stable system prompt, low temperature if supported by the selected API call, and explicit required Markdown sections.
- Mermaid syntax may be invalid if the model overcomplicates it -> Prompt for simple flowchart or graph syntax focused only on key services and flows.
- Route ambiguity with slash-containing team names -> Register the analyze path carefully so it does not interfere with existing `/techstack` and `/` routes.

## Migration Plan

1. Add `app/agents/`, `app/tools/`, and `app/pipeline/` modules with `__init__.py` files as needed.
2. Add analysis utilities and unit tests for document merging, markdown loading, agent input preparation, and team-to-app mapping.
3. Add `RepositoryAnalysisAgent` with deterministic prompt construction and test its call boundary through monkeypatching.
4. Add the orchestrator and tests for successful output, missing docs folder, missing tech stack JSON, and output file creation.
5. Add the FastAPI analyze endpoint and endpoint tests with the orchestrator monkeypatched.
6. Keep rollback simple by removing the new endpoint import and new analysis modules if the change needs to be reverted before release.

## Open Questions

- The repository does not currently include a tech stack JSON fixture. Implementation should add a minimal mock tech stack file for `ride-sharing-app` or allow tests to inject tech stack data while still supporting file loading in the production path.
- The exact OpenAI model can follow the existing project default (`gpt-4.1-mini`) unless a different model is configured later.