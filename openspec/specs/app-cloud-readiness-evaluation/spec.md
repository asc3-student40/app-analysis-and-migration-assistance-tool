## ADDED Requirements

### Requirement: Agent SHALL evaluate each extracted technology via registered tools
The system SHALL evaluate each technology in each repository using the tool registry and classify outcomes as PASS, UPGRADE_REQUIRED, REWRITE_REQUIRED, or UNKNOWN.

#### Scenario: Supported technology with acceptable version passes
- **WHEN** a repository technology is supported and its current version meets or exceeds policy minimum
- **THEN** the system classifies the technology as PASS and includes a success recommendation

#### Scenario: Supported technology below policy version requires upgrade
- **WHEN** a repository technology is supported but its current version is lower than policy minimum
- **THEN** the system classifies the technology as UPGRADE_REQUIRED and includes upgrade guidance

#### Scenario: Unsupported technology requires rewrite
- **WHEN** a repository technology is marked unsupported by policy
- **THEN** the system classifies the technology as REWRITE_REQUIRED and includes modernization recommendation

#### Scenario: Unknown technology is flagged for human analysis
- **WHEN** a repository technology is not found in supported or unsupported policy sets
- **THEN** the system classifies the technology as UNKNOWN and marks it for human analysis

### Requirement: System SHALL derive one overall app readiness status using precedence rules
The system SHALL compute overall readiness from all per-technology outcomes using deterministic precedence.

#### Scenario: Rewrite-required technology forces not-ready outcome
- **WHEN** any evaluated technology is REWRITE_REQUIRED
- **THEN** overall application status is NOT_READY

#### Scenario: Unknown technology forces needs-analysis when no rewrite blockers exist
- **WHEN** at least one technology is UNKNOWN and none are REWRITE_REQUIRED
- **THEN** overall application status is NEEDS_ANALYSIS

#### Scenario: Upgrade-required technology sets upgrades-required when no higher-priority blockers exist
- **WHEN** at least one technology is UPGRADE_REQUIRED and none are REWRITE_REQUIRED or UNKNOWN
- **THEN** overall application status is UPGRADES_REQUIRED

#### Scenario: All technologies pass yields ready-for-cloud
- **WHEN** all evaluated technologies are PASS
- **THEN** overall application status is READY

### Requirement: Agent SHALL return structured app readiness output
The system SHALL return JSON containing app identity, overall status, summary reasoning, and per-repository technology evaluations.

#### Scenario: Structured JSON includes required top-level and per-tech fields
- **WHEN** readiness evaluation completes
- **THEN** output includes `app_name`, `overall_status`, `summary`, and `repos[]` entries where each technology includes `tech`, `current_version`, `required_version`, `status`, and `recommendation`

### Requirement: System SHALL generate concise reasoning summary from evaluated results
The system SHALL generate a concise but insightful summary that explains readiness decision, key blockers, upgrade actions, and modernization needs.

#### Scenario: Summary reflects computed outcomes without changing status decisions
- **WHEN** summary generation runs after deterministic evaluation
- **THEN** the summary text explains computed outcomes and does not override or mutate computed status fields
