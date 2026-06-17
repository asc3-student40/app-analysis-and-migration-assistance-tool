## 1. Agent and Intent Foundation

- [x] 1.1 Create app/agents/tech_query_agent.py with a TechQueryAgent class entrypoint that accepts user_query and policy data.
- [x] 1.2 Implement lightweight intent classification for tech_version_check, tech_only_check, list_supported, and list_unsupported.
- [x] 1.3 Add robust query parsing for technology name and optional version extraction, including fallback handling for unknown formats.

## 2. MCP Tool Registry Integration

- [x] 2.1 Wire TechQueryAgent to invoke check_tech_support, get_minimum_version, compare_versions, and generate_recommendation via mcp/tool_registry.py.
- [x] 2.2 Implement list_supported and list_unsupported flows using existing tools/policy_tools.py and tools/support_tools.py through registry-registered tool functions.
- [x] 2.3 Add response composition paths for ✅ Supported, ⚠️ Upgrade Required, ❌ Not Supported, and ❓ Unknown outputs.

## 3. Orchestrator and API Endpoint

- [x] 3.1 Create app/pipeline/tech_query_orchestrator.py to load cloud_requirements.json, initialize the registry, register required tools, and execute TechQueryAgent.
- [x] 3.2 Add GET /tech-query endpoint in app/main.py that accepts query, delegates to the orchestrator, and returns concise text output.
- [x] 3.3 Add endpoint-level error handling for missing/invalid query and policy/tool invocation failures with clear client-facing messages.

## 4. Tests and Validation

- [x] 4.1 Add unit tests for TechQueryAgent intent classification and evaluation paths for version check, tech-only, list-supported, list-unsupported, and unknown technology.
- [x] 4.2 Add unit tests for tech_query_orchestrator tool registration and query execution flow.
- [x] 4.3 Add API tests for GET /tech-query to validate successful responses and error handling for invalid input.
- [x] 4.4 Run the full test suite and verify existing endpoints remain unaffected.

## 5. MCP Server and Editor Integration

- [x] 5.1 Create app/mcp/server.py as a runnable MCP server entrypoint that registers the app policy tools.
- [x] 5.2 Add .vscode/mcp.json with local launch configuration pointing to the app MCP server.
- [x] 5.3 Add tests that validate required MCP tool names are exposed and callable.
- [x] 5.4 Document or validate local startup flow so developers can run API and MCP tooling without port/process confusion.
