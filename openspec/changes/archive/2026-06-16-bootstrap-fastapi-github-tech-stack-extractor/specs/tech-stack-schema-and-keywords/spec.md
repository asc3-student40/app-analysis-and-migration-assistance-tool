## ADDED Requirements

### Requirement: Tech keyword constants are centrally maintained
The system SHALL define a shared constant list of common technologies including at least React, Node.js, Python, AWS, and Docker.

#### Scenario: Keyword list is imported by extraction logic
- **WHEN** extraction logic needs technology terms
- **THEN** it can import a single maintained list from the constants module

### Requirement: API schemas define tech stack response shape
The system MUST define Pydantic models for repository tech stack output and API response payloads.

#### Scenario: Repo tech stack item is represented
- **WHEN** repository extraction output is created
- **THEN** each item includes `repo_name` and `tech_stack` fields with correct types

### Requirement: Response model supports multiple repositories
The system SHALL support returning multiple repository tech stack records in one API response model.

#### Scenario: API response includes repository list
- **WHEN** the service returns aggregated extraction results
- **THEN** the response model validates a list of repository tech stack objects
