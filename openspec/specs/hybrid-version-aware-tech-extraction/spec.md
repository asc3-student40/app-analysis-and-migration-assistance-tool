# hybrid-version-aware-tech-extraction

## Purpose
Define hybrid extraction behavior for returning version-aware technology items from repository README content.

## Requirements

### Requirement: Rule-based extractor returns version-aware technology items
The system SHALL parse README markdown to detect known technologies and optional versions, returning objects with fields `name` and `version` where missing versions are `null`.

#### Scenario: Versioned technologies are present
- **WHEN** README contains phrases like `Spring Boot 2.7`, `Java 17`, or `Node.js v18`
- **THEN** extractor returns corresponding items with canonical names and normalized version values

#### Scenario: Technology appears without explicit version
- **WHEN** README includes a known technology name without version text
- **THEN** extractor returns the technology item with `version` set to `null`

### Requirement: LLM extractor returns strict JSON technology array
The system MUST request LLM extraction using a strict prompt, validate response content against a structured schema, and safely return a JSON array of `{name, version}` objects.

#### Scenario: LLM response is valid structured output
- **WHEN** LLM returns schema-valid technology items
- **THEN** extractor returns parsed list preserving canonical `name` and optional `version` values

#### Scenario: LLM response fails schema validation once
- **WHEN** first LLM response is malformed or fails schema validation
- **THEN** extractor retries extraction once before applying fallback behavior

#### Scenario: LLM response is invalid after retry
- **WHEN** LLM response cannot be validated as required technology array after retry
- **THEN** extractor handles the failure gracefully and returns an empty list without crashing

### Requirement: Hybrid extractor merges deterministic and fallback results
The system SHALL run rule-based extraction first, trigger LLM fallback when results are empty or below threshold, and deduplicate merged output by technology name.

#### Scenario: Rule-based output is sufficient
- **WHEN** rule-based extractor returns at least threshold matches
- **THEN** hybrid extractor returns deduplicated rule-based results without invoking LLM fallback

#### Scenario: Rule-based output is sparse
- **WHEN** rule-based extractor returns fewer than threshold matches
- **THEN** hybrid extractor invokes LLM fallback and merges results preferring entries that include version information
