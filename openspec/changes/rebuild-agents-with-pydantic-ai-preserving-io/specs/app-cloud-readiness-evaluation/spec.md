## ADDED Requirements

### Requirement: Cloud readiness agent SHALL be pydantic-ai constructed
The system SHALL construct `AppCloudReadinessAgent` with pydantic-ai for LLM-assisted stages while preserving deterministic policy evaluation and summary contracts.

#### Scenario: Deterministic per-technology evaluation remains unchanged
- **WHEN** policy and extracted technologies are evaluated
- **THEN** status classification precedence and tool-driven evaluation behavior remain unchanged

#### Scenario: Summary contract remains unchanged
- **WHEN** cloud-readiness summary generation succeeds
- **THEN** summary output remains valid for `CloudReadinessSummary` with the same required fields

#### Scenario: Required summary failure behavior remains unchanged
- **WHEN** summary generation cannot produce model-valid output after configured retries
- **THEN** the agent fails clearly with equivalent runtime error semantics
