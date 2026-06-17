# repository-architecture-analysis

## Purpose
Define repository architecture analysis behavior that synthesizes tech stack JSON and unstructured markdown documentation into a structured architecture document.

## Requirements

### Requirement: Team identifier maps to mock application documentation
The system SHALL derive an application name from the provided tech stack JSON `team` value by taking the final segment after `/` and removing a trailing `-team` suffix when present.

#### Scenario: Team name includes organization and team suffix
- **WHEN** the team value is `cloud-mins-demo/ride-sharing-app-team`
- **THEN** the derived application name is `ride-sharing-app`

#### Scenario: Team name has no team suffix
- **WHEN** the team value is `cloud-mins-demo/ride-sharing-app`
- **THEN** the derived application name is `ride-sharing-app`

### Requirement: Analysis tools prepare reusable agent input
The system SHALL provide reusable analysis helper functions for deriving application names, loading markdown files from a folder, merging multiple documents, and preparing a combined agent input payload from tech stack JSON and markdown documents.

#### Scenario: Markdown files are loaded from app documentation folder
- **WHEN** markdown files exist under `app/mock_data/{app_name}/docs/`
- **THEN** the loader returns their text content for downstream architecture analysis

#### Scenario: Multiple documents are prepared for analysis
- **WHEN** a tech stack JSON object and multiple markdown document strings are provided
- **THEN** the prepared agent input contains the original tech stack data and a merged documentation string

### Requirement: Repository analysis agent generates structured architecture Markdown
The system SHALL provide a `RepositoryAnalysisAgent` that sends tech stack JSON and merged markdown documentation to OpenAI using a deterministic software-architect prompt and returns a structured Markdown architecture document.

#### Scenario: Agent receives tech stack and documentation
- **WHEN** the agent is given valid tech stack JSON and markdown documents
- **THEN** it requests architecture synthesis from OpenAI using the required structured prompt

#### Scenario: Architecture Markdown is generated
- **WHEN** OpenAI returns architecture analysis text
- **THEN** the agent returns clean Markdown containing `Overview`, `Tech Stack Summary`, `Functional Description`, `Service Composition`, `Interaction Patterns`, `Data Flow`, `Architecture Summary`, `Key Inferences`, and `Uncertainties` sections

#### Scenario: Mermaid diagram is included
- **WHEN** the agent generates the architecture document
- **THEN** the Markdown includes a Mermaid flowchart or graph diagram focused on key services and flows

### Requirement: Repository analysis orchestrator creates architecture output
The system SHALL provide an orchestration flow that loads tech stack JSON, derives the application name, loads markdown documents from `app/mock_data/{app_name}/docs/`, runs the repository analysis agent, and saves generated Markdown to `output/{app_name}_architecture.md`.

#### Scenario: Analysis completes successfully
- **WHEN** tech stack JSON exists for a team and the derived documentation folder exists
- **THEN** the orchestrator returns the generated Markdown and writes it to `output/{app_name}_architecture.md`

#### Scenario: Documentation folder is missing
- **WHEN** the derived `app/mock_data/{app_name}/docs/` folder does not exist
- **THEN** the orchestrator fails with a clear error that identifies the missing folder

#### Scenario: Tech stack JSON is missing
- **WHEN** no corresponding tech stack JSON can be loaded for the requested team
- **THEN** the orchestrator fails with a clear error that identifies the missing tech stack input