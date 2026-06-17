# tech-stack-schema-and-keywords

## Purpose
Define shared keyword constants and response schemas for repository tech stack extraction.

## Requirements

### Requirement: Tech keyword constants are centrally maintained
The system SHALL define and maintain a canonical shared technology keyword list that covers common frontend, backend, cloud, and tooling technologies, including Java ecosystem entries such as Java, Spring, Spring Boot, Spring MVC, Spring Data JPA, Hibernate, Maven, and Gradle.

#### Scenario: Keyword list is imported by extraction logic
- **WHEN** extraction logic needs technology terms
- **THEN** it can import a single maintained list from the constants module

#### Scenario: Java ecosystem technologies are present in README
- **WHEN** README references Java ecosystem technologies
- **THEN** rule-based extraction can match those technologies using canonical keyword entries

### Requirement: API schemas define tech stack response shape
The system MUST define Pydantic models for repository tech stack output and API response payloads using structured technology items that include `name` and optional `version` fields.

#### Scenario: Repo tech stack item is represented
- **WHEN** repository extraction output is created
- **THEN** each repository item includes `repo_name` and `tech_stack`, where `tech_stack` is a list of `{name, version}` objects

### Requirement: Response model supports multiple repositories
The system SHALL support returning multiple repository tech stack records in one API response model with the queried team identifier.

#### Scenario: API response includes repository list
- **WHEN** the service returns aggregated extraction results for a team query
- **THEN** the response model validates the team name and a list of repository tech stack objects
