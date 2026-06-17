## MODIFIED Requirements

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