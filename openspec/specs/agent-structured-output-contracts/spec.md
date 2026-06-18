## Purpose

Define and enforce shared structured output contracts for analysis and readiness
agents so downstream rendering and orchestration remain schema-validated and
deterministic.

## Requirements

### Requirement: System SHALL define unified validated output schemas for analysis and readiness agents
The system SHALL define shared Pydantic schemas for architecture analysis and cloud-readiness evaluation so both agents produce reusable and validated data contracts.

#### Scenario: Architecture document schema is available
- **WHEN** architecture analysis is generated
- **THEN** output conforms to an `ArchitectureDoc` schema with fields for overview, stack summary, functional/service views, interaction/data flow, inferences, uncertainties, and Mermaid diagram content

#### Scenario: Readiness evaluation schemas are available
- **WHEN** cloud-readiness output is generated
- **THEN** output conforms to `TechEvaluation`, `RepoEvaluation`, `CloudReadinessSummary`, and `AppCloudReadinessResponse` schemas

### Requirement: System SHALL validate all LLM-assisted agent outputs before returning
The system SHALL validate LLM-assisted outputs in all necessary application paths that currently rely on free-form parsing, including technology extraction and tech-query parsing, and reject or retry malformed responses.

#### Scenario: Validation is enforced for LLM-based technology extraction
- **WHEN** LLM extraction is used in hybrid tech extraction
- **THEN** output is validated against a structured extraction schema before being returned to callers

#### Scenario: Validation is enforced for tech-query structured parsing
- **WHEN** natural-language tech-query parsing invokes an LLM-assisted parse path
- **THEN** parse output is validated against the expected intent/entity schema before downstream evaluation

#### Scenario: Validation failure triggers one retry
- **WHEN** an LLM-generated extraction or parse payload fails schema validation
- **THEN** the system retries generation once and only then applies deterministic fallback behavior

### Requirement: System SHALL provide deterministic renderers for structured agent outputs
The system SHALL provide reusable rendering utilities that transform validated structured models into presentation formats without changing semantic content.

#### Scenario: Architecture markdown renderer produces stable sections
- **WHEN** `render_architecture_markdown(ArchitectureDoc)` is called
- **THEN** it returns consistently ordered Markdown sections without duplicated content blocks

#### Scenario: Cloud summary markdown renderer renders summary structure
- **WHEN** `render_cloud_summary_markdown(AppCloudReadinessResponse)` is called
- **THEN** it renders overall readiness, blockers, upgrades, and modernization recommendations from the structured summary object
