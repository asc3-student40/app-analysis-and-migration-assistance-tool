## Why

Cloud migration readiness checks are currently static and require manual inspection of policy files, which slows triage and creates inconsistent outcomes. An interactive natural-language query flow is needed so teams can quickly evaluate technology support, version readiness, and policy gaps using consistent MCP-style tool reasoning.

## What Changes

- Add an interactive Tech Query Agent that interprets user queries and routes evaluation through registered tools rather than hardcoded branching.
- Add a Tech Query Orchestrator that loads policy data, initializes and registers tools, invokes the agent, and returns concise human-readable results.
- Add a new HTTP endpoint, GET /tech-query?query=<user_input>, to expose interactive policy evaluation.
- Add an executable MCP server entrypoint that exposes the same policy tools for editor-side MCP clients.
- Add workspace MCP client configuration in `.vscode/mcp.json` so local VS Code integration can discover and invoke app tools.
- Support four primary intents: technology with version checks, technology-only checks, list supported technologies, and list unsupported technologies.
- Standardize output labels and messages for supported, upgrade-required, unsupported, and unknown technologies.

## Capabilities

### New Capabilities
- `interactive-tech-query-agent`: Natural-language, MCP-style technology policy query and response generation for support, version readiness, and policy listings.

### Modified Capabilities
- `fastapi-project-bootstrap`: Extend API behavior with a new GET /tech-query endpoint that delegates to orchestrated agent logic and returns concise text responses.

## Impact

- Affected code:
  - app/agents/tech_query_agent.py (new)
  - app/pipeline/tech_query_orchestrator.py (new)
  - app/mcp/server.py (new)
  - app/main.py (endpoint addition)
  - tests for agent, orchestrator, and endpoint behavior
  - tests for MCP server tool exposure and dispatch behavior
  - .vscode/mcp.json (new workspace MCP configuration)
- Reused components:
  - tools/policy_tools.py
  - tools/support_tools.py
  - mcp/tool_registry.py
  - app/mock_data/policies/cloud_requirements.json
- API impact:
  - New endpoint GET /tech-query
- Dependencies:
  - No new external frameworks; existing project dependencies only
