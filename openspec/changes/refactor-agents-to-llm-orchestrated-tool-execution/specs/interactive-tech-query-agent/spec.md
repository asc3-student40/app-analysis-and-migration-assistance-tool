## MODIFIED Requirements

### Requirement: Agent SHALL classify supported tech-query intents
The system SHALL classify incoming natural-language queries into supported intent categories (`tech_version_check`, `tech_only_check`, `list_supported`, `list_unsupported`) using an LLM-orchestrated step loop that validates structured decisions and preserves deterministic fallback behavior.

#### Scenario: Structured parse resolves intent and entities
- **WHEN** a user query is provided
- **THEN** the agent obtains intent/entity decisions through stepwise LLM actions validated as `thought`, `action`, and `input`

#### Scenario: Structured parse fails validation
- **WHEN** parsing output fails schema validation
- **THEN** the agent retries parsing once and then falls back to existing deterministic parsing logic

#### Scenario: Deterministic evaluation remains unchanged
- **WHEN** intent and entities are resolved
- **THEN** the agent continues invoking existing registry tools for support/version decisions and response generation

### Requirement: Agent SHALL evaluate policy readiness through registry tools
The system SHALL evaluate support and version readiness by executing LLM-selected one-tool actions through the MCP-style registry rather than hardcoded control flow.

#### Scenario: Version check determines pass/fail and recommendation
- **WHEN** a tech_version_check query is processed
- **THEN** the system uses LLM-selected actions that invoke check_tech_support, get_minimum_version, compare_versions, and generate_recommendation through the registry to produce the final evaluation

#### Scenario: Technology-only query returns support and minimum version
- **WHEN** a tech_only_check query is processed for a supported technology
- **THEN** the system uses LLM-selected actions that invoke check_tech_support and get_minimum_version through the registry and returns support status with recommended minimum version

#### Scenario: Unknown technology triggers human-analysis fallback
- **WHEN** check_tech_support returns unknown for the queried technology
- **THEN** the system returns an unknown-status response indicating the technology requires human analysis

#### Scenario: Each step is logged for transparency
- **WHEN** query processing runs through the action loop
- **THEN** the system logs step number, thought, selected action, tool input, and tool output
