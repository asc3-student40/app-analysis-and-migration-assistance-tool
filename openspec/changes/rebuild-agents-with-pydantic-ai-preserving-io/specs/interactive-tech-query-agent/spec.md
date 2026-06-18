## ADDED Requirements

### Requirement: Tech query agent SHALL be pydantic-ai constructed
The system SHALL construct `TechQueryAgent` with pydantic-ai for LLM-assisted parsing/orchestration paths while preserving deterministic baseline behavior.

#### Scenario: Deterministic fallback remains unchanged
- **WHEN** LLM-assisted parse/orchestration fails or is unavailable
- **THEN** the agent falls back to the existing deterministic evaluation and response behavior

#### Scenario: Multi-technology disjunctive handling remains stable
- **WHEN** a prompt includes disjunctive comparison patterns such as "A or B" or "A vs B"
- **THEN** the agent preserves deterministic multi-technology comparison behavior rather than collapsing to unstable single-entity responses

#### Scenario: User-facing response semantics remain unchanged
- **WHEN** a supported tech-query intent is processed
- **THEN** output status labeling and concise response semantics remain equivalent to pre-migration behavior
