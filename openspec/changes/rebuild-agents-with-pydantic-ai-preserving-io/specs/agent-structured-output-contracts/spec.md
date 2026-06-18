## ADDED Requirements

### Requirement: Agent structured output validation SHALL remain contract-first under pydantic-ai construction
The system SHALL preserve existing schema-first validation for agent outputs when migrating construction to pydantic-ai.

#### Scenario: Architecture output remains schema validated
- **WHEN** repository analysis completes
- **THEN** output is validated against `ArchitectureDoc` before downstream rendering or return

#### Scenario: Cloud-readiness output remains schema validated
- **WHEN** cloud-readiness evaluation and summary generation complete
- **THEN** outputs are validated against existing readiness schemas before return

#### Scenario: Tech-query parse output remains schema validated
- **WHEN** an LLM-assisted tech-query parse path is used
- **THEN** parse payloads are validated against existing intent/entity schema before policy evaluation

### Requirement: Migration MUST not alter schema field names or required fields
The system MUST preserve existing schema field names and required fields used by API and orchestration paths.

#### Scenario: Existing tests continue to assert unchanged schema contracts
- **WHEN** post-migration tests execute for agent and orchestrator paths
- **THEN** assertions for expected schema keys and required fields remain valid without contract rewrites
