# interactive-tech-query-agent

## Purpose
Define intent-driven, registry-backed policy query behavior for interactive technology support checks exposed through API and local MCP tooling.

## Requirements

### Requirement: Agent SHALL classify supported tech-query intents
The system SHALL classify incoming natural-language queries into supported intent categories: tech_version_check, tech_only_check, list_supported, or list_unsupported before evaluating policy support.

#### Scenario: Classify technology with explicit version query
- **WHEN** a user query includes a technology and explicit version token, such as "Java 17"
- **THEN** the system classifies intent as tech_version_check and proceeds with version-aware evaluation

#### Scenario: Classify listing query for supported technologies
- **WHEN** a user query requests supported technologies
- **THEN** the system classifies intent as list_supported and returns supported technologies from policy data

#### Scenario: Classify listing query for unsupported technologies
- **WHEN** a user query requests unsupported technologies
- **THEN** the system classifies intent as list_unsupported and returns unsupported technologies and reasons from policy data

### Requirement: Agent SHALL evaluate policy readiness through registry tools
The system SHALL evaluate support and version readiness by invoking registered tools via the MCP-style tool registry instead of hardcoded policy decision logic.

#### Scenario: Version check determines pass/fail and recommendation
- **WHEN** a tech_version_check query is processed
- **THEN** the system invokes check_tech_support, get_minimum_version, compare_versions, and generate_recommendation through the registry to produce the final evaluation

#### Scenario: Technology-only query returns support and minimum version
- **WHEN** a tech_only_check query is processed for a supported technology
- **THEN** the system invokes check_tech_support and get_minimum_version through the registry and returns support status with recommended minimum version

#### Scenario: Unknown technology triggers human-analysis fallback
- **WHEN** check_tech_support returns unknown for the queried technology
- **THEN** the system returns an unknown-status response indicating the technology requires human analysis

### Requirement: Agent responses SHALL be concise and human-readable
The system SHALL return concise text output with explicit status labels for supported, upgrade-required, unsupported, and unknown outcomes.

#### Scenario: Supported version query response format
- **WHEN** a queried technology version is policy-compliant
- **THEN** the response includes the ✅ Supported label and a readiness message

#### Scenario: Upgrade-required version query response format
- **WHEN** a queried technology version is below policy minimum
- **THEN** the response includes the ⚠️ Upgrade Required label and clear upgrade guidance

#### Scenario: Unsupported technology response format
- **WHEN** a queried technology is present in policy and marked unsupported
- **THEN** the response includes the ❌ Not Supported label and policy reason when available

#### Scenario: Unknown technology response format
- **WHEN** a queried technology is not present in policy
- **THEN** the response includes the ❓ Unknown label and indicates human analysis is required

### Requirement: System SHALL expose tools through a local MCP server
The system SHALL provide a runnable MCP server entrypoint that exposes policy evaluation and listing tools backed by the same application logic used by the TechQueryAgent flow.

#### Scenario: MCP server exposes required tool names
- **WHEN** the MCP server starts
- **THEN** it registers and exposes at least check_tech_support, get_minimum_version, compare_versions, generate_recommendation, list_supported_technologies, and list_unsupported_technologies

#### Scenario: MCP tool invocation returns consistent outputs
- **WHEN** an MCP client invokes a tool for a known policy case
- **THEN** the result matches the behavior and output semantics used by API-based tech-query evaluation

### Requirement: Workspace SHALL include MCP client configuration
The repository SHALL include `.vscode/mcp.json` configured for local development so VS Code can launch and connect to the app MCP server.

#### Scenario: Developer can discover MCP tools in VS Code
- **WHEN** a developer opens the repository in VS Code with MCP enabled
- **THEN** the MCP client reads `.vscode/mcp.json`, starts the configured server, and discovers the registered app tools
