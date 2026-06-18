## Why

Current agent LLM interactions rely on free-form responses and manual shaping, which makes validation, failure handling, and step-level control harder to enforce consistently. A focused refactor is needed now to standardize LLM execution on Pydantic-enforced schemas and add deterministic guardrails while preserving existing behavior and outputs.

## What Changes

- Refactor all agent LLM interaction points to structured, Pydantic-backed generation paths with explicit output models.
- Enforce `AgentDecision` schema (`thought`, `action`, `input`) for tool-loop decision steps.
- Add execution guardrails in each agent loop: step limits, allowed action validation, tool input validation, safe retry/termination on invalid actions, and final output schema validation.
- Add one retry for decision/output validation failures before safe termination.
- Improve observability by logging each reasoning step with step number, thought, action, input, and tool output.
- Preserve all existing business logic, decision rules, output shapes, APIs, and user-facing behavior.

## Capabilities

### New Capabilities
- `pydantic-ai-agent-execution-guardrails`: Standardized structured LLM decision/output generation and bounded, validated tool execution guardrails across agents.

### Modified Capabilities
- `agent-structured-output-contracts`: Tighten structured-output requirements to require schema-enforced generation and validation/retry semantics instead of manual parsing.
- `repository-architecture-analysis`: Preserve existing architecture synthesis behavior while refactoring decision flow to schema-constrained, guardrailed execution.
- `app-cloud-readiness-evaluation`: Preserve deterministic evaluation behavior while standardizing optional LLM summary generation and guardrailed structured interactions.
- `interactive-tech-query-agent`: Preserve deterministic baseline and fallback behavior while converting orchestrated LLM decisions to structured, validated, bounded execution.

## Impact

- Affected code:
  - `app/agents/repository_analysis_agent.py`
  - `app/agents/app_cloud_readiness_agent.py`
  - `app/agents/tech_query_agent.py`
  - `app/agents/llm_execution.py` (or equivalent shared LLM execution helpers)
  - related orchestrator call sites where needed without behavior changes
- Affected tests:
  - agent unit tests and orchestrator tests validating parity and guardrail handling
- API impact:
  - none expected; endpoint contracts and response payloads remain unchanged
- Dependency impact:
  - none expected beyond using existing Pydantic capabilities already in project stack
