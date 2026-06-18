## Context

The project currently provides FastAPI endpoints for repository tech-stack extraction and repository analysis, but policy readiness checks are not available as an interactive natural-language workflow. Policy data already exists in app/mock_data/policies/cloud_requirements.json, and reusable tool modules and an MCP-style registry are available. The requested change introduces a query agent that interprets user prompts, selects tools through the registry, and returns concise cloud-readiness guidance without adding external orchestration frameworks.

## Goals / Non-Goals

**Goals:**
- Introduce a TechQueryAgent that classifies user intent and uses registry-registered tools for evaluation rather than embedding policy logic directly in endpoint code.
- Add a Tech Query Orchestrator to centralize policy loading, registry initialization, tool registration, and agent invocation.
- Add GET /tech-query?query=<user_input> endpoint in the FastAPI app.
- Add an MCP server runtime entrypoint that exposes policy tools to MCP-compatible clients.
- Add `.vscode/mcp.json` workspace configuration to connect VS Code to the local MCP server.
- Support core intents: tech+version checks, tech-only checks, list supported technologies, list unsupported technologies, and unknown technology handling.
- Standardize concise human-readable output with status labels.

**Non-Goals:**
- No introduction of LangChain or external agent frameworks.
- No policy schema redesign or persistence changes.
- No multi-turn session memory or chat state.
- No change to existing /techstack and /analyze behavior.
- No remote/deployed MCP service; initial MCP integration is local development focused.

## Decisions

1. Keep intent classification lightweight and deterministic.
- Decision: Use simple parsing and pattern checks for version tokens and listing keywords.
- Rationale: Query types are narrow and well-defined, so deterministic logic is easier to test and maintain.
- Alternative considered: LLM-based classifier for all queries. Rejected due to unnecessary complexity and unstable behavior for constrained intents.

2. Use MCP tool registry as the execution boundary.
- Decision: Agent will resolve operations exclusively by invoking named tools from the registry (check_tech_support, get_minimum_version, compare_versions, generate_recommendation), plus list helpers exposed through existing support tooling.
- Rationale: Maintains modularity and aligns with required MCP-style reasoning.
- Alternative considered: Call policy/support functions directly from the agent. Rejected because it hardcodes decision logic and bypasses registry composition.

3. Centralize orchestration in a dedicated pipeline module.
- Decision: Implement app/pipeline/tech_query_orchestrator.py to load policy JSON once per request flow, register tools, initialize TechQueryAgent, and return final text.
- Rationale: Keeps app/main.py thin and allows isolated unit testing of orchestration wiring.
- Alternative considered: Build registry in endpoint handler. Rejected due to duplicated setup and reduced testability.

4. Return concise text responses with explicit status glyphs.
- Decision: Response format uses labels: ✅ Supported, ⚠️ Upgrade Required, ❌ Not Supported, ❓ Unknown.
- Rationale: Improves readability for human users and preserves minimal API surface for future UI integration.
- Alternative considered: JSON-first response model. Rejected for this endpoint because requirement prioritizes concise human-readable output.

5. Provide a thin MCP server adapter over existing tools.
- Decision: Add an `app/mcp/server.py` entrypoint that registers and exposes the existing tool set without duplicating domain logic.
- Rationale: Keeps one source of truth for policy logic and minimizes divergence between API flow and MCP flow.
- Alternative considered: Implement a separate MCP-only tool implementation. Rejected due to maintenance overhead and risk of inconsistent behavior.

6. Add checked-in VS Code MCP configuration.
- Decision: Commit `.vscode/mcp.json` with local server launch command and tool discovery wiring for this repository.
- Rationale: Enables consistent local onboarding and reduces per-developer setup drift.
- Alternative considered: Keep manual local setup instructions only. Rejected because setup errors were already observed.

## Risks / Trade-offs

- [Risk] Ambiguous queries may map to the wrong intent.
  → Mitigation: Prefer explicit pattern priority (list intents first, then version detection, then tech-only) and include tests for ambiguous examples.

- [Risk] Version parsing mismatches uncommon formats (e.g., vendor strings).
  → Mitigation: Implement conservative parsing for known numeric version forms and treat unparseable forms as tech-only checks.

- [Risk] Policy technology naming variants (e.g., SpringBoot vs Spring Boot) reduce hit rate.
  → Mitigation: Normalize case and whitespace in support tools/registry-backed lookups.

- [Risk] Endpoint may expose internal errors directly.
  → Mitigation: Orchestrator raises typed runtime errors and endpoint maps them to clear client-facing 4xx/5xx messages.

- [Risk] MCP server process and FastAPI process may run different code revisions during development.
  → Mitigation: Define a single launch command in `.vscode/mcp.json` and add validation tests for exposed MCP tool names.

- [Risk] MCP config can be environment-specific and break on different shells.
  → Mitigation: Use portable command configuration and document expected Python executable assumptions.
