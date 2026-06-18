## ADDED Requirements

### Requirement: Agents SHALL execute through an iterative LLM-directed action loop
The system SHALL run agent logic in iterative steps where each step requests one structured decision from the LLM, executes at most one tool action, updates state, and continues until completion.

#### Scenario: Step decision is produced from current state and available tools
- **WHEN** an agent starts with input state and registered tools
- **THEN** the LLM returns a structured decision containing `thought`, `action`, and `input` for the next step

#### Scenario: Non-final action dispatches through the tool registry
- **WHEN** the LLM action is not `final_answer`
- **THEN** the agent invokes the selected action via the existing tool registry and appends tool output to execution state

#### Scenario: Final action ends execution
- **WHEN** the LLM action is `final_answer`
- **THEN** the agent stops looping and returns a validated final response mapped to the agent output contract

### Requirement: Agents SHALL maintain stepwise execution state
The system SHALL persist execution state across steps including original input, decision/action history, and tool outputs needed for subsequent reasoning.

#### Scenario: Tool output becomes available to subsequent steps
- **WHEN** a tool call completes in a step
- **THEN** the resulting output is recorded in state and provided to the next LLM decision call

#### Scenario: Step guard prevents unbounded execution
- **WHEN** the number of iterative steps exceeds the configured maximum
- **THEN** the agent exits with a controlled fallback outcome rather than looping indefinitely

### Requirement: Agents SHALL emit readable execution traces
The system SHALL log each reasoning/action step in console output with step number, LLM thought, selected action, tool input, and tool output.

#### Scenario: Step log includes mandatory fields
- **WHEN** an action step is processed
- **THEN** the log output contains step index, `thought`, `action`, `input`, and action result payload

#### Scenario: Finalization log indicates completion
- **WHEN** execution reaches `final_answer`
- **THEN** the log indicates completion and includes summary metadata for the returned result
