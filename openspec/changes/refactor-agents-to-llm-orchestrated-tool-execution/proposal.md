## Why

Current agent flows are mostly deterministic and encode tool sequencing directly in code, which limits adaptability and makes intermediate reasoning opaque. We need agents that can choose the next tool dynamically via LLM-guided steps while preserving existing API contracts and minimal project structure changes.

## What Changes

- Add a shared LLM-orchestrated execution loop pattern for agents that iteratively selects one action/tool at a time.
- Refactor repository analysis, cloud readiness, and tech query agents to run through this loop instead of fixed direct sequencing.
- Require structured LLM decision payloads (`thought`, `action`, `input`) parsed with Pydantic models before execution.
- Add step-by-step execution logging for thought, action, tool input, and tool output, including step numbers.
- Preserve existing endpoints, orchestrators, and output schema contracts while changing internal execution behavior.

## Capabilities

### New Capabilities
- `llm-orchestrated-agent-execution`: Common behavior for iterative LLM-driven tool selection, state progression, and execution trace logging.

### Modified Capabilities
- `repository-architecture-analysis`: Change agent internals from direct generation flow to LLM-driven multi-step tool/action orchestration.
- `app-cloud-readiness-evaluation`: Change readiness evaluation from deterministic in-agent sequencing to LLM-selected tool steps and finalization.
- `interactive-tech-query-agent`: Change tech-query intent and response flow to LLM-selected tool calls with deterministic fallback safety.
- `agent-structured-output-contracts`: Extend structured validation to include step-decision parsing for orchestration actions.

## Impact

- Affected code: `app/agents/repository_analysis_agent.py`, `app/agents/app_cloud_readiness_agent.py`, `app/agents/tech_query_agent.py`, and shared execution/helper modules if reused.
- APIs: No route/path contract changes expected; behavior remains backward compatible at endpoint level.
- Dependencies: Reuse existing OpenAI/Pydantic stack; no new orchestration framework.
- Operations: Console output gains per-step reasoning/action logs for traceability.
