## Context

The current system can extract repository technologies and provide per-query policy checks, but it lacks full application-level readiness evaluation. Teams need a deterministic per-technology classification workflow plus a clear aggregate decision for migration planning. Existing policy tools, support tools, and MCP-style registry utilities are already available and should be reused to avoid duplicated logic.

## Goals / Non-Goals

**Goals:**
- Add an `AppCloudReadinessAgent` that evaluates each repository technology against policy support and version requirements using registry-registered tools.
- Add app-level aggregation rules that derive one final readiness status from per-technology outcomes.
- Add an orchestrator that loads extracted tech stack + policy inputs, registers tools, executes evaluation, and writes `output/{app_name}_cloud_readiness.json`.
- Add `GET /app-cloud-readiness/{team_name}` endpoint that runs the orchestrator and returns structured JSON.
- Add a concise LLM-generated summary that explains key blockers, upgrade actions, and modernization needs.

**Non-Goals:**
- No new external orchestration framework.
- No redesign of existing policy schema or extractor schema.
- No replacement of existing `/tech-query` or `/techstack` behavior.
- No persistent state or multi-turn memory for readiness evaluation.

## Decisions

1. Keep evaluation logic tool-driven via registry.
- Decision: Every per-technology decision uses registered tool calls (`check_tech_support`, `get_minimum_version`, `compare_versions`, `generate_recommendation`) instead of direct hardcoded policy branching in the agent.
- Rationale: Preserves modularity and keeps one authoritative decision surface.
- Alternative considered: Agent-native branching over policy dicts. Rejected due to duplicated business rules and higher maintenance risk.

2. Separate deterministic evaluation from narrative reasoning.
- Decision: Agent performs deterministic status computation first, then calls LLM only for summary generation from computed results.
- Rationale: Maintains predictable outputs for statuses while still providing readable insight.
- Alternative considered: LLM-first evaluation and classification. Rejected because classification consistency and testability would degrade.

3. Use explicit app-level precedence rules.
- Decision: Aggregate in strict order: any REWRITE_REQUIRED => NOT_READY; else any UNKNOWN => NEEDS_ANALYSIS; else any UPGRADE_REQUIRED => UPGRADES_REQUIRED; else READY.
- Rationale: Makes final status deterministic and easy to reason about in testing and stakeholder communication.
- Alternative considered: weighted scoring model. Rejected as unnecessary complexity for current needs.

4. Integrate endpoint with existing team-to-app lookup patterns.
- Decision: Endpoint uses `team_name` input and orchestrator-compatible app-name derivation/output conventions similar to existing analysis flows.
- Rationale: Consistent API ergonomics and output file naming.
- Alternative considered: introduce separate app-name endpoint variant first. Rejected to minimize API sprawl.

## Risks / Trade-offs

- [Risk] Incomplete or missing versions in extracted tech stack produce ambiguous upgrade decisions.
  → Mitigation: treat missing versions on supported technologies as `UPGRADE_REQUIRED` only when policy requires strict version comparison; include recommendation text clearly.

- [Risk] Unknown technologies can dominate final decision and reduce immediate actionability.
  → Mitigation: preserve `NEEDS_ANALYSIS` status with explicit list of unknown technologies and suggested next review action.

- [Risk] LLM summary could drift from deterministic statuses.
  → Mitigation: generate summary from computed evaluation payload and keep status fields authoritative.

- [Risk] Endpoint may fail when extractor output is unavailable for the requested team.
  → Mitigation: return clear client-facing errors for missing inputs and keep JSON output contract explicit.
