## 1. Project Foundation

- [x] 1.1 Create the `app/` module structure with `github/`, `models/`, and `constants/` subfolders.
- [x] 1.2 Add initial Python dependencies for `fastapi`, `pydantic`, `requests`, and `python-dotenv`.
- [x] 1.3 Add `app/main.py` and initialize a FastAPI app with a placeholder endpoint.

## 2. Configuration and Constants

- [x] 2.1 Implement `app/config.py` to load environment variables via `python-dotenv`.
- [x] 2.2 Expose `GITHUB_TOKEN` and `OPENAI_API_KEY` from configuration for shared use.
- [x] 2.3 Implement `app/constants/tech_keywords.py` with a curated common-technology keyword list.

## 3. GitHub Integration Layer

- [x] 3.1 Implement `app/github/client.py` with a reusable `requests`-based GitHub client and authenticated headers.
- [x] 3.2 Add `get_team_repos(team_name_or_org)` with minimal pagination and error handling.
- [x] 3.3 Add `get_readme(owner, repo)` with README retrieval and graceful error behavior.

## 4. Service and Data Models

- [x] 4.1 Implement `app/models/schema.py` with `RepoTechStack` and API response Pydantic models.
- [x] 4.2 Implement `app/github/service.py` function to fetch all repositories for a team or org.
- [x] 4.3 Implement `app/github/service.py` function to fetch README content per repository and return clean structured data.

## 5. Verification and Readability

- [x] 5.1 Verify imports and module boundaries remain simple and extensible without async or database dependencies.
- [x] 5.2 Run a quick local smoke check of the placeholder endpoint and service-level data flow.
- [x] 5.3 Confirm code readability and remove unnecessary complexity before handoff.
