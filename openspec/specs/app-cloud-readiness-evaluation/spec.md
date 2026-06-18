## Purpose

Specify deterministic cloud-readiness evaluation behavior and structured output
contracts for per-technology classification, aggregate status, and summary
generation.

## Requirements

### Requirement: Agent SHALL evaluate each extracted technology via registered tools
The system SHALL evaluate each technology in each repository using the tool registry and classify outcomes as PASS, UPGRADE_REQUIRED, UNSUPPORTED, or UNKNOWN.

#### Scenario: Supported technology with acceptable version passes
- **WHEN** a repository technology is supported and its current version meets or exceeds policy minimum
- **THEN** the system classifies the technology as PASS and includes a success recommendation

#### Scenario: Supported technology below policy version requires upgrade
- **WHEN** a repository technology is supported but its current version is lower than policy minimum
- **THEN** the system classifies the technology as UPGRADE_REQUIRED and includes upgrade guidance

#### Scenario: Unsupported technology is marked unsupported
- **WHEN** a repository technology is marked unsupported by policy
- **THEN** the system classifies the technology as UNSUPPORTED and includes modernization recommendation

#### Scenario: Unknown technology is flagged for human analysis
- **WHEN** a repository technology is not found in supported or unsupported policy sets
- **THEN** the system classifies the technology as UNKNOWN and marks it for human analysis

### Requirement: System SHALL derive one overall app readiness status using precedence rules
The system SHALL compute overall readiness from all per-technology outcomes using deterministic precedence.

#### Scenario: Unsupported technology forces not-ready outcome
- **WHEN** any evaluated technology is UNSUPPORTED
- **THEN** overall application status is NOT_READY

#### Scenario: Unknown technology forces needs-analysis when no unsupported blockers exist
- **WHEN** at least one technology is UNKNOWN and none are UNSUPPORTED
- **THEN** overall application status is NEEDS_ANALYSIS

#### Scenario: Upgrade-required technology sets upgrades-required when no higher-priority blockers exist
- **WHEN** at least one technology is UPGRADE_REQUIRED and none are UNSUPPORTED or UNKNOWN
- **THEN** overall application status is UPGRADES_REQUIRED

#### Scenario: All technologies pass yields ready-for-cloud
- **WHEN** all evaluated technologies are PASS
- **THEN** overall application status is READY

### Requirement: Agent SHALL return structured app readiness output
The system SHALL return JSON containing app identity, a structured summary object, and per-repository technology evaluations.

#### Scenario: Structured JSON includes required top-level and per-tech fields
- **WHEN** readiness evaluation completes
- **THEN** output includes `app_name`, `summary`, and `repos[]` where each technology includes `tech`, `current_version`, `required_version`, `status`, and `recommendation`

#### Scenario: Structured summary includes readiness reasoning buckets
- **WHEN** summary generation completes
- **THEN** `summary` includes `overall_status`, `summary`, `blockers`, `upgrades_required`, and `modernization_recommendations`

### Requirement: System SHALL generate concise reasoning summary from evaluated results
The system SHALL generate concise, structured reasoning that separates critical blockers, version upgrades, and modernization guidance without mutating deterministic status decisions.

#### Scenario: Structured summary reflects computed outcomes without changing status decisions
- **WHEN** summary generation runs after deterministic evaluation
- **THEN** summary output validates against the structured summary schema and preserves computed status outcomes

#### Scenario: Summary generation retries once on schema validation failure
- **WHEN** the first LLM summary response fails structured schema validation
- **THEN** the system retries generation once before falling back to deterministic summary construction
