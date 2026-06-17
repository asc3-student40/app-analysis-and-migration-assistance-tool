## MODIFIED Requirements

### Requirement: System SHALL validate all LLM-assisted agent outputs before returning
The system SHALL validate LLM-assisted outputs in all necessary application paths that rely on free-form parsing, including step decisions used for tool orchestration, and reject or retry malformed responses.

#### Scenario: Validation is enforced for LLM-based technology extraction
- **WHEN** LLM extraction is used in hybrid tech extraction
- **THEN** output is validated against a structured extraction schema before being returned to callers

#### Scenario: Validation is enforced for tech-query structured parsing
- **WHEN** natural-language tech-query parsing invokes an LLM-assisted parse path
- **THEN** parse output is validated against the expected intent/entity schema before downstream evaluation

#### Scenario: Validation is enforced for orchestration decisions
- **WHEN** an agent receives an LLM step response for tool orchestration
- **THEN** the response is validated against a structured decision model containing `thought`, `action`, and `input` before any tool execution

#### Scenario: Validation failure triggers one retry
- **WHEN** an LLM-generated extraction, parse, or orchestration payload fails schema validation
- **THEN** the system retries generation once and only then applies deterministic fallback behavior
