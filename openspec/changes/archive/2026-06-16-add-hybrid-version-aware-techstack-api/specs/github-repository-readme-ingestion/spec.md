## MODIFIED Requirements

### Requirement: Service returns structured repository README data
The system SHALL provide service-layer functions that aggregate repositories and their README content into clean structured data suitable for downstream extraction and team-level tech stack API responses.

#### Scenario: Some README requests fail
- **WHEN** README retrieval fails for one or more repositories
- **THEN** the service continues processing other repositories and returns structured results with failure information for affected repositories

#### Scenario: Team-level ingestion output is prepared for extraction
- **WHEN** repository and README data are requested for a team
- **THEN** the service returns per-repository records that include repository identity and README content in a form consumable by extraction modules

#### Scenario: Team slug retrieval is supported
- **WHEN** a caller provides org and team slug identifiers
- **THEN** ingestion retrieves repositories from the GitHub team repositories endpoint and returns README-ready records for extraction
