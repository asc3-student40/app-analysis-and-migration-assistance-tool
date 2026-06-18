## MODIFIED Requirements

### Requirement: Agent SHALL classify supported tech-query intents
The system SHALL classify incoming natural-language queries into supported intent categories (`tech_version_check`, `tech_only_check`, `list_supported`, `list_unsupported`) using a structured, schema-validated parsing step backed by Pydantic models, while preserving deterministic fallback behavior and existing response outcomes.

#### Scenario: Structured parse resolves intent and entities
- **WHEN** a user query is provided
- **THEN** the agent attempts schema-validated structured parsing for intent, technology name, and optional version before evaluation

#### Scenario: Structured parse fails validation
- **WHEN** parsing output fails schema validation
- **THEN** the agent retries parsing once and then falls back to existing deterministic parsing logic

#### Scenario: Deterministic evaluation remains unchanged
- **WHEN** intent and entities are resolved
- **THEN** the agent continues invoking existing registry tools for support/version decisions and response generation
