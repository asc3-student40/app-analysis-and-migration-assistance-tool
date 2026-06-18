## MODIFIED Requirements

### Requirement: System SHALL define unified validated output schemas for analysis and readiness agents
The system SHALL define shared Pydantic schemas for architecture analysis and cloud-readiness evaluation so both agents produce reusable and validated data contracts, and SHALL also define a shared `AgentDecision` schema for tool-loop decision steps in LLM-orchestrated agent flows.

#### Scenario: Architecture document schema is available
- **WHEN** architecture analysis is generated
- **THEN** output conforms to an `ArchitectureDoc` schema with fields for overview, stack summary, functional/service views, interaction/data flow, inferences, uncertainties, and Mermaid diagram content

#### Scenario: Readiness evaluation schemas are available
- **WHEN** cloud-readiness output is generated
- **THEN** output conforms to `TechEvaluation`, `RepoEvaluation`, `CloudReadinessSummary`, and `AppCloudReadinessResponse` schemas

#### Scenario: Tool-loop decision schema is available
- **WHEN** an LLM-orchestrated agent selects the next execution action
- **THEN** the decision payload conforms to an `AgentDecision` schema with `thought`, `action`, and `input`

### Requirement: System SHALL validate all LLM-assisted agent outputs before returning
The system SHALL validate LLM-assisted outputs in all necessary application paths that currently rely on free-form parsing, including technology extraction and tech-query parsing, and SHALL enforce schema-constrained generation with one retry before deterministic fallback behavior.

#### Scenario: Validation is enforced for LLM-based technology extraction
- **WHEN** LLM extraction is used in hybrid tech extraction
- **THEN** output is validated against a structured extraction schema before being returned to callers

#### Scenario: Validation is enforced for tech-query structured parsing
- **WHEN** natural-language tech-query parsing invokes an LLM-assisted parse path
- **THEN** parse output is validated against the expected intent/entity schema before downstream evaluation

#### Scenario: Validation failure triggers one retry
- **WHEN** an LLM-generated extraction or parse payload fails schema validation
- **THEN** the system retries generation once and only then applies deterministic fallback behavior
