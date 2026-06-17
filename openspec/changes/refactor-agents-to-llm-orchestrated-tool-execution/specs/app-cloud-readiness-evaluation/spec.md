## MODIFIED Requirements

### Requirement: Agent SHALL evaluate each extracted technology via registered tools
The system SHALL evaluate technologies through an iterative LLM-orchestrated loop where each step selects the next policy tool/action through the registry and classifies outcomes as PASS, UPGRADE_REQUIRED, UNSUPPORTED, or UNKNOWN.

#### Scenario: LLM directs readiness tool sequence
- **WHEN** cloud-readiness evaluation begins for extracted technologies
- **THEN** the LLM selects each next action (support check, minimum version lookup, version comparison, recommendation) step-by-step via structured decisions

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

#### Scenario: Step execution is transparently logged
- **WHEN** each readiness action step runs
- **THEN** logs include step number, LLM thought, selected action, tool input, and tool output
