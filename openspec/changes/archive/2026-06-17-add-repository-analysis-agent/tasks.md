## 1. Module Structure and Fixtures

- [x] 1.1 Create `app/agents/`, `app/tools/`, and `app/pipeline/` packages with `__init__.py` files.
- [x] 1.2 Add a mock tech stack JSON fixture for `ride-sharing-app` containing team `cloud-mins-demo/ride-sharing-app-team` and representative repository tech stack data.
- [x] 1.3 Ensure generated architecture documents are written under an `output/` directory created when needed.

## 2. Analysis Utilities

- [x] 2.1 Implement `derive_app_name(team: str)` to take the final `/` segment and remove a trailing `-team` suffix.
- [x] 2.2 Implement `load_markdown_files(folder_path)` to load markdown document text from a folder and raise a clear error when the folder is missing.
- [x] 2.3 Implement `merge_documents(docs: List[str])` to combine multiple markdown documents into one analysis string.
- [x] 2.4 Implement `prepare_agent_input(tech_stack, docs)` to preserve tech stack JSON and merged documentation for agent use.

## 3. Repository Analysis Agent

- [x] 3.1 Implement `RepositoryAnalysisAgent` with a deterministic software-architect system prompt matching the required sections and Mermaid diagram instruction.
- [x] 3.2 Use the existing OpenAI dependency directly without external agent frameworks.
- [x] 3.3 Return generated Markdown text and raise clear runtime errors when OpenAI configuration or generation fails.

## 4. Orchestration Pipeline

- [x] 4.1 Implement tech stack JSON loading for a requested team using the derived app name and mock data fixture path.
- [x] 4.2 Implement the repository analysis orchestration flow: load tech stack JSON, derive app name, load docs, run agent, save output, and return Markdown.
- [x] 4.3 Handle missing tech stack JSON and missing documentation folder with clear error messages.

## 5. FastAPI Integration

- [x] 5.1 Add `GET /analyze/{team_name}` behavior using a path capture that preserves slash-containing team names.
- [x] 5.2 Call the repository analysis orchestrator from the endpoint and return generated Markdown.
- [x] 5.3 Translate orchestrator input errors into clear client-facing HTTP errors without changing existing endpoints.

## 6. Tests and Validation

- [x] 6.1 Add unit tests for `derive_app_name`, markdown loading, document merging, and agent input preparation.
- [x] 6.2 Add agent tests that monkeypatch the OpenAI call boundary and verify required prompt/output handling.
- [x] 6.3 Add orchestrator tests for successful generation, output file creation, missing tech stack JSON, and missing docs folder.
- [x] 6.4 Add FastAPI endpoint tests for generated Markdown response, slash-containing team names, and missing input errors.
- [x] 6.5 Run the project test suite and resolve failures related to this change.