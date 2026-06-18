## ADDED Requirements

### Requirement: Agent construction SHALL use pydantic-ai primitives
The system SHALL construct all application agents with pydantic-ai primitives rather than custom non-pydantic-ai construction loops.

#### Scenario: Repository analysis agent uses pydantic-ai construction
- **WHEN** `RepositoryAnalysisAgent` is initialized for execution
- **THEN** its LLM execution path is constructed through pydantic-ai agent primitives

#### Scenario: Cloud readiness agent uses pydantic-ai construction
- **WHEN** `AppCloudReadinessAgent` is initialized for execution
- **THEN** its LLM execution path is constructed through pydantic-ai agent primitives

#### Scenario: Tech query agent uses pydantic-ai construction
- **WHEN** `TechQueryAgent` is initialized for execution
- **THEN** its LLM execution path is constructed through pydantic-ai agent primitives

### Requirement: Construction migration MUST preserve existing contracts
The system MUST preserve current functional behavior, input contracts, and output contracts while migrating agent construction to pydantic-ai.

#### Scenario: Endpoint request/response contracts remain unchanged
- **WHEN** the application serves existing API routes that depend on these agents
- **THEN** request and response payload structures remain compatible with current schema and tests

#### Scenario: Existing deterministic fallback behavior remains available
- **WHEN** LLM-assisted paths fail or are unavailable
- **THEN** the system preserves existing deterministic fallbacks and failure semantics
