# OpenSpec Traceability Matrix

Scope: Active OpenSpec changes and corresponding implementation and verification evidence.

## Change: refactor-agents-to-pydantic-ai-guardrails

### pydantic-ai-agent-execution-guardrails
- Requirement: schema-validated decisions, bounded loop, allowed-action restrictions, step tracing.
- Implementation:
  - app/agents/llm_execution.py
  - app/agents/tech_query_agent.py
  - app/agents/repository_analysis_agent.py
- Verification:
  - tests/test_tech_query_agent.py
  - tests/test_repository_analysis_agent.py

### interactive-tech-query-agent
- Requirement: intent classification, registry-backed evaluations, deterministic fallback behavior.
- Implementation:
  - app/agents/tech_query_agent.py
  - app/tools/support_tools.py
  - app/tools/policy_tools.py
- Verification:
  - tests/test_tech_query_agent.py
  - tests/test_mcp_server.py

### app-cloud-readiness-evaluation
- Requirement: deterministic per-tech evaluation, status precedence, validated structured summary.
- Implementation:
  - app/agents/app_cloud_readiness_agent.py
  - app/models/schema.py
- Verification:
  - tests/test_app_cloud_readiness_agent.py

### repository-architecture-analysis
- Requirement: orchestration with validated architecture output and safe invalid-action handling.
- Implementation:
  - app/agents/repository_analysis_agent.py
  - app/agents/llm_execution.py
- Verification:
  - tests/test_repository_analysis_agent.py

## Change: refactor-agents-to-llm-orchestrated-tool-execution

### llm-orchestrated-agent-execution
- Requirement: iterative one-tool-per-step loop, stepwise state, max-step fallback.
- Implementation:
  - app/agents/llm_execution.py
- Verification:
  - tests/test_tech_query_agent.py
  - tests/test_repository_analysis_agent.py

### repository-architecture-analysis (delta)
- Requirement: dynamic tool selection with step logs and schema-validated final payload.
- Implementation:
  - app/agents/repository_analysis_agent.py
- Verification:
  - tests/test_repository_analysis_agent.py

### app-cloud-readiness-evaluation (delta)
- Requirement: per-tech policy comparison remains deterministic with structured summary generation.
- Implementation:
  - app/agents/app_cloud_readiness_agent.py
- Verification:
  - tests/test_app_cloud_readiness_agent.py

## Tool-call fallback coverage (agent internals)
- Tech query per-tool fallback behavior:
  - app/agents/tech_query_agent.py
  - tests/test_tech_query_agent.py::test_deterministic_has_fallback_for_each_tool_call
- Cloud readiness per-tool fallback behavior:
  - app/agents/app_cloud_readiness_agent.py
  - tests/test_app_cloud_readiness_agent.py::test_cloud_readiness_has_fallback_for_each_tool_call
- Repository analysis tool-call fallback behavior:
  - app/agents/repository_analysis_agent.py
  - tests/test_repository_analysis_agent.py::test_repository_tool_call_error_recovers_via_tool_fallback
