## ADDED Requirements

### Requirement: Agents SHALL generate tool-loop decisions using a validated decision schema
The system SHALL require LLM-generated tool-loop decisions to conform to a structured `AgentDecision` model containing `thought`, `action`, and `input`, without relying on manual JSON parsing logic.

#### Scenario: Decision generation returns schema-valid action payload
- **WHEN** an agent requests the next decision step from an LLM
- **THEN** the returned payload validates against `AgentDecision` before tool dispatch

#### Scenario: Decision generation fails schema validation
- **WHEN** the first decision payload fails `AgentDecision` validation
- **THEN** the system retries generation once and terminates safely if validation still fails

### Requirement: Agents SHALL enforce bounded and restricted execution guardrails
The system SHALL enforce bounded reasoning and controlled tool execution by applying max-step limits, allowed-action restrictions, and pre-dispatch tool input validation.

#### Scenario: Invalid action is rejected and retried once
- **WHEN** an LLM decision includes an action outside known tool names and `final_answer`
- **THEN** the system retries decision generation once and safely terminates if the action remains invalid

#### Scenario: Tool input validation blocks malformed dispatch
- **WHEN** an LLM decision provides invalid tool input for the selected action
- **THEN** the system prevents tool execution and follows safe retry/termination behavior

#### Scenario: Step limit prevents unbounded reasoning loops
- **WHEN** an agent reaches its configured maximum number of decision steps
- **THEN** execution terminates safely without running additional LLM/tool steps

### Requirement: Agents SHALL log step-wise structured execution traces
The system SHALL log each execution step with step number, thought, action, input, and tool output summary to improve observability without changing business behavior.

#### Scenario: Step execution is logged for each decision and tool call
- **WHEN** an agent executes a reasoning step
- **THEN** logs include step number, selected action, provided input, and resulting tool output

#### Scenario: Retry and termination events are explicitly logged
- **WHEN** validation retries or safe termination paths occur
- **THEN** logs include retry reason and terminal outcome metadata for debugging and auditability
