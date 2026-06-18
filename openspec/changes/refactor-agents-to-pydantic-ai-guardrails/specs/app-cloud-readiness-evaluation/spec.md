## MODIFIED Requirements

### Requirement: System SHALL generate concise reasoning summary from evaluated results
The system SHALL generate concise, structured reasoning that separates critical blockers, version upgrades, and modernization guidance without mutating deterministic status decisions, and SHALL validate summary generation through schema-constrained Pydantic output with one retry on validation failure.

#### Scenario: Structured summary reflects computed outcomes without changing status decisions
- **WHEN** summary generation runs after deterministic evaluation
- **THEN** summary output validates against the structured summary schema and preserves computed status outcomes

#### Scenario: Summary generation retries once on schema validation failure
- **WHEN** the first LLM summary response fails structured schema validation
- **THEN** the system retries generation once before falling back to deterministic summary construction
