## MODIFIED Requirements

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